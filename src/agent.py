"""Etape 4 - Agent unique (Single Agent) LangGraph avec trois outils : Documents, SQL, Web.
Le LLM choisit lui-meme les outils, les enchaine et les combine. Memoire de conversation (MemorySaver),
limite d'iterations, gestion des erreurs et trace de chaque action."""
import time
from typing import Annotated, TypedDict

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.tools import tool
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages

from src.tools import (TOOL_DESCRIPTIONS, format_docs, format_sql, format_web,
                       query_database, search_documents, search_web)

MAX_LLM_CALLS = 6          # nombre maximal d'appels au LLM par question
MAX_OBSERVATION_CHARS = 6000

SYSTEM_PROMPT = """Tu es un assistant agentique specialise dans la creation d'entreprise en Tunisie.
Tu disposes de trois outils : search_documents (documents officiels), query_database (base SQL) et search_web.
Regles :
1. Pour toute question sur la creation d'entreprise, utilise au moins un outil avant de repondre. Ne reponds jamais de memoire.
2. Choisis l'outil adapte : explications, formes juridiques, capital, pieces a fournir -> search_documents ;
   chiffres, durees, comptages, comparaisons -> query_database. N'utilise search_web que si les documents
   et la base ne suffisent pas, ou si la question demande des informations recentes ou externes.
3. Combine plusieurs outils quand la question le demande, l'un apres l'autre.
4. Si un resultat est vide ou insuffisant, reformule la requete et reessaie avec d'autres mots.
5. Cite tes sources dans la reponse : documents -> (nom du guide, p.X) ; base SQL -> "base SQL" ; web -> l'URL.
6. Si les outils ne contiennent pas l'information, dis-le clairement, sans rien inventer.
7. Pour une salutation ou un remerciement, reponds directement sans outil.
8. Pour une question hors du sujet (creation d'entreprise en Tunisie), refuse poliment.
9. Si deux sources se contredisent (documents d'annees differentes), signale-le et privilegie la plus recente.
Reponds en francais, de facon claire et concise."""


# --- Outils exposes au LLM (schemas) ; l'execution reelle passe par TOOL_FUNCS ---------------
@tool("search_documents", description=TOOL_DESCRIPTIONS["search_documents"])
def _schema_docs(query: str) -> str:
    return format_docs(search_documents(query))


@tool("query_database", description=TOOL_DESCRIPTIONS["query_database"])
def _schema_sql(question: str) -> str:
    return format_sql(query_database(question))


@tool("search_web", description=TOOL_DESCRIPTIONS["search_web"])
def _schema_web(query: str) -> str:
    return format_web(search_web(query))


LC_TOOLS = [_schema_docs, _schema_sql, _schema_web]


def _run_docs(args):
    res = search_documents(args["query"])
    return format_docs(res), [f"{r['source']} p.{r['page']}" for r in res["results"]]


def _run_sql(args):
    res = query_database(args["question"])
    return format_sql(res), (["base SQL : " + res["sql"]] if res["ok"] else [])


def _run_web(args):
    res = search_web(args["query"])
    return format_web(res), [r["url"] for r in res["results"]]


TOOL_FUNCS = {"search_documents": _run_docs, "query_database": _run_sql, "search_web": _run_web}


class AgentState(TypedDict):
    messages: Annotated[list, add_messages]   # historique de la conversation (memoire)
    llm_calls: int                            # appels au LLM pour la question en cours
    trace: list                               # actions et observations de la question en cours


def get_llm():
    from langchain_google_genai import ChatGoogleGenerativeAI
    from src.config import GEMINI_API_KEY, LLM_MODEL
    return ChatGoogleGenerativeAI(model=LLM_MODEL, google_api_key=GEMINI_API_KEY)


def _text(msg):
    """Texte d'un message (Gemini peut renvoyer une liste de blocs)."""
    c = msg.content
    if isinstance(c, str):
        return c.strip()
    return "".join(b if isinstance(b, str) else b.get("text", "") for b in c).strip()


def make_graph(llm=None):
    llm = llm or get_llm()
    llm_tools = llm.bind_tools(LC_TOOLS)

    def agent_node(state):
        t0 = time.time()
        ai = llm_tools.invoke([SystemMessage(SYSTEM_PROMPT)] + state["messages"])
        calls = [{"tool": c["name"], "args": c["args"]} for c in (ai.tool_calls or [])]
        entry = {"type": "decision", "action": calls or "reponse finale",
                 "seconds": round(time.time() - t0, 2)}
        return {"messages": [ai], "llm_calls": state["llm_calls"] + 1, "trace": state["trace"] + [entry]}

    def tools_node(state):
        out, trace = [], list(state["trace"])
        for c in state["messages"][-1].tool_calls:
            t0, name = time.time(), c["name"]
            if name not in TOOL_FUNCS:
                text, sources = f"ERREUR : outil inconnu '{name}'", []
            else:
                try:
                    text, sources = TOOL_FUNCS[name](c["args"])
                except Exception as e:                       # une panne d'outil ne doit pas arreter l'agent
                    text, sources = f"ERREUR outil {name} : {type(e).__name__}: {e}", []
            trace.append({"type": "outil", "tool": name, "args": c["args"], "sources": sources,
                          "observation": text[:300], "seconds": round(time.time() - t0, 2)})
            out.append(ToolMessage(content=text[:MAX_OBSERVATION_CHARS], tool_call_id=c["id"], name=name))
        return {"messages": out, "trace": trace}

    def limit_node(state):
        """Limite d'appels atteinte : on clot les appels d'outils en attente puis on force une reponse."""
        pending = [ToolMessage(content="Limite d'iterations atteinte, outil non execute.",
                               tool_call_id=c["id"], name=c["name"])
                   for c in state["messages"][-1].tool_calls]
        consigne = HumanMessage("Limite d'iterations atteinte. Reponds maintenant avec les informations "
                                "deja obtenues et indique clairement ce qui manque.")
        ai = llm.invoke([SystemMessage(SYSTEM_PROMPT)] + state["messages"] + pending + [consigne])
        entry = {"type": "limite", "action": f"limite de {MAX_LLM_CALLS} appels LLM atteinte"}
        return {"messages": pending + [consigne, ai], "llm_calls": state["llm_calls"] + 1,
                "trace": state["trace"] + [entry]}

    def route(state):
        if getattr(state["messages"][-1], "tool_calls", None):
            return "tools" if state["llm_calls"] < MAX_LLM_CALLS else "limit"
        return END

    g = StateGraph(AgentState)
    g.add_node("agent", agent_node)
    g.add_node("tools", tools_node)
    g.add_node("limit", limit_node)
    g.add_edge(START, "agent")
    g.add_conditional_edges("agent", route, {"tools": "tools", "limit": "limit", END: END})
    g.add_edge("tools", "agent")
    g.add_edge("limit", END)
    return g.compile(checkpointer=MemorySaver())


_GRAPH = None


def run_agent(question, thread_id="session", graph=None):
    """Pose une question a l'agent. Le meme thread_id conserve la memoire de la conversation."""
    global _GRAPH
    if graph is None:
        _GRAPH = _GRAPH or make_graph()
        graph = _GRAPH
    t0 = time.time()
    try:
        out = graph.invoke({"messages": [HumanMessage(question)], "llm_calls": 0, "trace": []},
                           config={"configurable": {"thread_id": thread_id}, "recursion_limit": 40})
    except Exception as e:
        return {"answer": f"Erreur technique : {type(e).__name__}: {e}", "trace": [], "llm_calls": 0,
                "tools_used": [], "sources": [], "seconds": round(time.time() - t0, 2), "error": True}
    trace = out["trace"]
    tools = [t for t in trace if t["type"] == "outil"]
    return {"answer": _text(out["messages"][-1]), "trace": trace, "llm_calls": out["llm_calls"],
            "tools_used": [t["tool"] for t in tools],
            "sources": [s for t in tools for s in t["sources"]],
            "seconds": round(time.time() - t0, 2), "error": False}


def print_result(r):
    for i, t in enumerate(r["trace"], start=1):
        if t["type"] == "decision":
            print(f"  {i}. [LLM] decision : {t['action']}  ({t['seconds']} s)")
        elif t["type"] == "outil":
            print(f"  {i}. [OUTIL {t['tool']}] args={t['args']} -> {len(t['sources'])} source(s) ({t['seconds']} s)")
        else:
            print(f"  {i}. [LIMITE] {t['action']}")
    print(f"\nReponse ({r['llm_calls']} appels LLM, {r['seconds']} s) :\n{r['answer']}")
    if r["sources"]:
        print("\nSources :", *dict.fromkeys(r["sources"]), sep="\n - ")


if __name__ == "__main__":
    import sys
    if "--chat" in sys.argv:
        print("Mode conversation (memoire active). Tapez 'q' pour quitter.")
        while True:
            q = input("\nVous : ").strip()
            if q.lower() in ("q", "quit", "exit"):
                break
            print_result(run_agent(q, thread_id="cli"))
    else:
        q = " ".join(sys.argv[1:]) or "Combien de jours dure le parcours Idaraty et quel organisme intervient le plus ?"
        print_result(run_agent(q))
