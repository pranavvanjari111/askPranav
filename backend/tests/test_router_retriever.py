import pytest
from langchain_core.embeddings import DeterministicFakeEmbedding

from app.ai.keyword_router import KeywordRouter
from app.ai.retriever import Retriever
from tests.conftest import make_settings


def test_keyword_router_core_answers(site, keyword_entries):
    r = KeywordRouter(keyword_entries, site)
    assert "pranavvanjari856@gmail.com" in r.route("what's his email").response
    assert r.route("can I see his resume").category == "resume"
    assert r.route("where did he study").category == "education"
    assert r.route("What certifications does he have?").category == "certifications"
    assert r.route("how many leetcode problems?").category == "problem_solving"
    assert r.route("What's his AI expertise?").category == "ai_expertise"
    assert r.route("what has he built").category == "projects"
    assert r.route("what are his skills").category == "skills"
    assert r.route("why should I hire Pranav?").category == "why_hire"
    assert r.route("Tell me about Pranav").category == "about"


def test_specific_topics_win_over_general_ones(site, keyword_entries):
    r = KeywordRouter(keyword_entries, site)
    assert r.route("what are his AI skills").category == "ai_expertise"  # not "skills"
    assert r.route("tell me about Pranav's projects").category == "projects"  # not "about"


def test_every_suggested_question_in_the_ui_gets_an_instant_answer(site, keyword_entries):
    """Dossier rows, prompt cards, chips and metric tiles all ask a question; none should need the model."""
    r = KeywordRouter(keyword_entries, site)
    chat = site["chat"]
    questions = [s["prompt"] for s in chat["sections"]] + [c["question"] for c in chat["promptCards"]]
    questions += chat["generativeChips"] + [h["prompt"] for h in site["highlights"]]
    missing = [q for q in questions if r.route(q) is None]
    assert not missing, f"no instant answer for: {missing}"


def test_section_answers_are_built_from_the_data(site, keyword_entries):
    r = KeywordRouter(keyword_entries, site)
    skills = r.route("\u2726 Tech stack")
    assert skills.category == "generative_skills"
    for label in ("**Languages:**", "**Frameworks:**", "**Databases:**", "**Tools:**"):
        assert label in skills.response
    assert "| Metric | Value | Context |" in r.route("\u2726 Key metrics").response
    edu = r.route("\u2726 Education").response
    assert "PCCoER" in edu and "8.30/10 CGPA" in edu and "85%" in edu
    projects = r.route("what are his four major projects").response
    assert "4 major projects" in projects and "ChatMe" in projects and "Autonomous AI Customer Support Agent" in projects
    ai = r.route("ai expertise").response
    for topic in ("RAG", "LLMs", "LangGraph", "AI Agents", "Multi-Agent Systems"):
        assert topic in ai
    certs = r.route("certifications").response
    assert "Udemy" in certs and certs.count("HackerRank") == 2
    ps = r.route("problem solving").response
    assert "300+" in ps and "leetcode.com/u/pranavvv0108" in ps and "codechef.com/users/pranavvv01" in ps
    about = r.route("tell me about pranav").response
    assert "PCCoER" in about and "Career goals" in about


def test_short_keywords_need_whole_words(site, keyword_entries):
    r = KeywordRouter(keyword_entries, site)
    assert r.route("tell me about recovery planning") is None  # "cv" must not match inside "recovery"
    assert r.route("send me the cv").category == "resume"


def test_entries_can_require_a_profile_field(site):
    entry = [{"category": "phone", "requires": "phone", "keywords": ["phone"], "response": "Call {phone}"}]
    assert KeywordRouter(entry, site).route("what is his phone") is None  # no phone number in the profile
    with_phone = {**site, "profile": {**site["profile"], "phone": "+91 00000 00000"}}
    assert KeywordRouter(entry, with_phone).route("what is his phone").response == "Call +91 00000 00000"


def test_no_match_falls_through(site, keyword_entries):
    assert KeywordRouter(keyword_entries, site).route("how does he approach debugging distributed systems") is None


async def test_keyword_retrieval_finds_the_right_document():
    r = Retriever(make_settings(), embeddings=None, use_mongo=False)
    info = await r.build()
    assert info["mode"] == "keyword" and info["documents"] >= 8
    docs = await r.retrieve("tell me about his leetcode and dsa practice")
    assert docs[0].metadata["source"] == "problem-solving.md"
    assert any(d.metadata["source"] == "contact.md" for d in docs)  # contact always included


async def test_unmatched_query_falls_back_to_summary():
    r = Retriever(make_settings(), embeddings=None, use_mongo=False)
    await r.build()
    docs = r.keyword_search("zzzz qqqq")
    assert docs[0].metadata["source"] == "summary.md"


async def test_memory_vector_mode_with_embeddings():
    r = Retriever(make_settings(), embeddings=DeterministicFakeEmbedding(size=32), use_mongo=False)
    info = await r.build()
    assert info["mode"] == "memory"
    assert len(await r.retrieve("anything at all", k=2)) >= 2


async def test_broken_embeddings_degrade_to_keyword():
    class Broken(DeterministicFakeEmbedding):
        def embed_documents(self, texts):
            raise RuntimeError("no network")

        async def aembed_documents(self, texts):
            raise RuntimeError("no network")

    r = Retriever(make_settings(), embeddings=Broken(size=8), use_mongo=False)
    assert (await r.build())["mode"] == "keyword"
    assert await r.retrieve("skills")  # still answers
