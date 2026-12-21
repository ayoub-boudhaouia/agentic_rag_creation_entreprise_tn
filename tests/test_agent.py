"""Tests de l'agent avec un faux LLM (aucun appel reseau) : outils, combinaison, limite, memoire, erreurs."""
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.messages import AIMessage
from langchain_core.outputs import ChatGeneration, ChatResult

import src.agent as A


class FakeChat(BaseChatModel):
    script: list
    i: int = 0
    seen: list = []

    @property
    def _llm_type(self):
        return "fake"

    def bind_tools(self, tools, **kw):
        return self

    def _generate(self, messages, stop=None, run_manager=None, **kw):
        self.seen.append(len(messages))
        if isinstance(self.script[min(self.i, len(self.script) - 1)], Exception):
            raise self.script[min(self.i, len(self.script) - 1)]
        msg = self.script[min(self.i, len(self.script) - 1)]
        self.i += 1
        return ChatResult(generations=[ChatGeneration(message=msg)])


def appel(name, **args):
    return AIMessage(content="", tool_calls=[{"name": name, "args": args, "id": f"id{name}", "type": "tool_call"}])


def faux_outils():
    A.TOOL_FUNCS = {
        "search_documents": lambda a: ("[D1] SA : 5000 Dinars", ["Guide ONUDI p.11"]),
        "query_database": lambda a: ("SQL : SELECT ...\n23", ["base SQL : SELECT ..."]),
        "search_web": lambda a: ("[W1] APII - https://x.tn", ["https://x.tn"]),
    }


def run(script, question="q", thread="t"):
    faux_outils()
    llm = FakeChat(script=script, seen=[])
    return A.run_agent(question, thread_id=thread, graph=A.make_graph(llm)), llm


def test_un_outil_puis_reponse():
    r, _ = run([appel("search_documents", query="capital SA"), AIMessage(content="5000 dinars (Guide ONUDI, p.11).")])
    assert r["answer"].startswith("5000") and r["llm_calls"] == 2
    assert r["tools_used"] == ["search_documents"] and r["sources"] == ["Guide ONUDI p.11"]
    A.print_result(r)


def test_reponse_directe_sans_outil():
    r, _ = run([AIMessage(content="Bonjour ! Comment puis-je vous aider ?")], question="Bonjour")
    assert r["tools_used"] == [] and r["llm_calls"] == 1


def test_combinaison_de_trois_sources():
    r, _ = run([appel("search_documents", query="a"), appel("query_database", question="b"),
                appel("search_web", query="c"), AIMessage(content="Synthese des trois sources.")])
    assert r["tools_used"] == ["search_documents", "query_database", "search_web"] and r["llm_calls"] == 4


def test_limite_d_iterations():
    boucle = [appel("search_documents", query=f"boucle {i}") for i in range(A.MAX_LLM_CALLS)]   # messages distincts
    r, _ = run(boucle + [AIMessage(content="Reponse partielle.")])
    assert r["answer"] == "Reponse partielle." and any(t["type"] == "limite" for t in r["trace"])
    assert r["llm_calls"] == A.MAX_LLM_CALLS + 1


def test_memoire_de_conversation():
    faux_outils()
    llm = FakeChat(script=[AIMessage(content="Reponse 1."), AIMessage(content="Reponse 2.")], seen=[])
    g = A.make_graph(llm)
    A.run_agent("premiere question", thread_id="m", graph=g)
    A.run_agent("et la deuxieme ?", thread_id="m", graph=g)
    assert llm.seen[1] > llm.seen[0], llm.seen          # le 2e appel voit la 1re question et la 1re reponse
    A.run_agent("question dans un autre fil", thread_id="autre", graph=g)
    assert llm.seen[2] == llm.seen[0]                   # autre thread : memoire separee


def test_outil_inconnu_et_panne_d_outil():
    faux_outils()
    def casse(a): raise ConnectionError("Ollama arrete")
    A.TOOL_FUNCS["search_documents"] = casse
    llm = FakeChat(script=[appel("outil_inexistant", x=1), appel("search_documents", query="q"),
                           AIMessage(content="Je n'ai pas pu consulter les documents.")], seen=[])
    r = A.run_agent("q", thread_id="e", graph=A.make_graph(llm))
    obs = [t["observation"] for t in r["trace"] if t["type"] == "outil"]
    assert "outil inconnu" in obs[0] and "ConnectionError" in obs[1] and not r["error"]


def test_erreur_du_llm_ne_plante_pas():
    r, _ = run([TimeoutError("Gemini indisponible")])
    assert r["error"] and "TimeoutError" in r["answer"]


if __name__ == "__main__":
    for name, fn in list(globals().items()):
        if name.startswith("test_"):
            fn(); print("OK ", name)
