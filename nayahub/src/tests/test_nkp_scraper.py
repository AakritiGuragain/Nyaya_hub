import time
from pathlib import Path

from src.domain.models.precedent import RawCase, NKPExtraction
from src.ports.output.scraper_port import PrecedentScraperPort

FIXTURES = Path(__file__).parent / "fixtures"


def test_precedent_scraper_port_is_abstract():
    import inspect
    assert inspect.isabstract(PrecedentScraperPort)


def test_raw_case_requires_nkp_index_and_text():
    case = RawCase(
        nkp_index="NKP 2080 - Decision No. 10245",
        case_text="The Supreme Court held that...",
        statute_source="Labor Act, 2074"
    )
    assert case.nkp_index == "NKP 2080 - Decision No. 10245"
    assert case.statute_source == "Labor Act, 2074"


def test_raw_case_allows_empty_statute_source():
    case = RawCase(
        nkp_index="NKP 2079 - Decision No. 9001",
        case_text="Ruling text here",
        statute_source=""
    )
    assert case.statute_source == ""


def test_nkp_extraction_has_doctrine_and_recommendation():
    ext = NKPExtraction(
        judicial_doctrine="Contracts under duress are voidable.",
        actionable_recommendation="File rescission petition within 35 days."
    )
    assert "voidable" in ext.judicial_doctrine
    assert "35 days" in ext.actionable_recommendation


# --- Task 4: list page parser ---

def test_parse_list_page_returns_case_urls():
    from src.adapters.output.nkp_scraper_adapter import NKPScraperAdapter
    adapter = NKPScraperAdapter()
    html = (FIXTURES / "nkp_list.html").read_text(encoding="utf-8")

    urls = adapter._parse_list_page(html)

    assert len(urls) > 0
    assert all(isinstance(u, str) for u in urls)
    assert all("full_detail" in u for u in urls)


# --- Task 5: detail page parser ---

def test_parse_detail_page_returns_raw_case():
    from src.adapters.output.nkp_scraper_adapter import NKPScraperAdapter
    adapter = NKPScraperAdapter()
    html = (FIXTURES / "nkp_detail.html").read_text(encoding="utf-8")

    case = adapter._parse_detail_page(html)

    assert case is not None
    assert len(case.nkp_index) > 0
    assert len(case.case_text) > 50
    assert isinstance(case.statute_source, str)


def test_parse_detail_page_returns_none_on_empty_html():
    from src.adapters.output.nkp_scraper_adapter import NKPScraperAdapter
    adapter = NKPScraperAdapter()

    result = adapter._parse_detail_page("<html><body></body></html>")

    assert result is None


# --- Task 6: limit enforcement ---

def test_fetch_cases_respects_limit(monkeypatch):
    from src.adapters.output.nkp_scraper_adapter import NKPScraperAdapter
    adapter = NKPScraperAdapter()
    list_html = (FIXTURES / "nkp_list.html").read_text(encoding="utf-8")
    detail_html = (FIXTURES / "nkp_detail.html").read_text(encoding="utf-8")

    def fake_get(url, timeout):
        class FakeResp:
            status_code = 200
            text = list_html if url.endswith("/") else detail_html
            def raise_for_status(self): pass
        return FakeResp()

    monkeypatch.setattr(adapter._session, "get", fake_get)
    monkeypatch.setattr(time, "sleep", lambda _: None)

    results = adapter.fetch_cases(limit=2)

    assert len(results) <= 2
    assert all(isinstance(r, RawCase) for r in results)


# --- Task 7: PrecedentIngestionService ---

import pytest
from unittest.mock import AsyncMock, MagicMock
from src.application.services.precedent_ingestion import PrecedentIngestionService


def make_mock_scraper(cases):
    scraper = MagicMock(spec=PrecedentScraperPort)
    scraper.fetch_cases.return_value = cases
    return scraper


def make_mock_pool(execute_return=None):
    conn = AsyncMock()
    conn.execute.return_value = execute_return
    pool = MagicMock()
    pool.acquire.return_value.__aenter__ = AsyncMock(return_value=conn)
    pool.acquire.return_value.__aexit__ = AsyncMock(return_value=None)
    return pool, conn


@pytest.mark.asyncio
async def test_ingestion_calls_llm_once_per_case():
    cases = [
        RawCase(nkp_index="NKP 2080 - No. 1", case_text="Text one", statute_source="Labor Act"),
        RawCase(nkp_index="NKP 2080 - No. 2", case_text="Text two", statute_source="Civil Code"),
    ]
    scraper = make_mock_scraper(cases)
    llm = AsyncMock()
    llm.generate_structured_output.return_value = NKPExtraction(
        judicial_doctrine="Doctrine A",
        actionable_recommendation="Do X"
    )
    vector = AsyncMock()
    pool, _ = make_mock_pool()

    service = PrecedentIngestionService(scraper=scraper, llm_port=llm, vector_port=vector, db_pool=pool)
    await service.run(limit=2)

    assert llm.generate_structured_output.call_count == 2


@pytest.mark.asyncio
async def test_ingestion_inserts_extracted_fields_into_db():
    cases = [
        RawCase(nkp_index="NKP 2080 - No. 99", case_text="Ruling body text", statute_source="Labor Act, 2074"),
    ]
    scraper = make_mock_scraper(cases)
    llm = AsyncMock()
    extraction = NKPExtraction(
        judicial_doctrine="Termination without notice is unlawful.",
        actionable_recommendation="File claim within 35 days."
    )
    llm.generate_structured_output.return_value = extraction
    vector = AsyncMock()
    pool, conn = make_mock_pool()

    service = PrecedentIngestionService(scraper=scraper, llm_port=llm, vector_port=vector, db_pool=pool)
    await service.run(limit=1)

    conn.execute.assert_called_once()
    sql, *args = conn.execute.call_args[0]
    assert "nkp_precedents" in sql
    assert "NKP 2080 - No. 99" in args
    assert "Termination without notice is unlawful." in args
    assert "File claim within 35 days." in args


@pytest.mark.asyncio
async def test_ingestion_calls_ensure_embeddings_at_end():
    scraper = make_mock_scraper([])
    llm = AsyncMock()
    vector = AsyncMock()
    pool, _ = make_mock_pool()

    service = PrecedentIngestionService(scraper=scraper, llm_port=llm, vector_port=vector, db_pool=pool)
    await service.run(limit=0)

    vector.ensure_embeddings.assert_called_once()


@pytest.mark.asyncio
async def test_ingestion_returns_count_of_inserted_rows():
    cases = [
        RawCase(nkp_index="NKP 2080 - No. 1", case_text="Text", statute_source=""),
        RawCase(nkp_index="NKP 2080 - No. 2", case_text="Text", statute_source=""),
    ]
    scraper = make_mock_scraper(cases)
    llm = AsyncMock()
    llm.generate_structured_output.return_value = NKPExtraction(
        judicial_doctrine="D", actionable_recommendation="R"
    )
    vector = AsyncMock()
    pool, _ = make_mock_pool()

    service = PrecedentIngestionService(scraper=scraper, llm_port=llm, vector_port=vector, db_pool=pool)
    count = await service.run(limit=2)

    assert count == 2


@pytest.mark.integration
@pytest.mark.asyncio
async def test_ingestion_skips_on_conflict(db_pool):
    """Re-seeding the same nkp_index must not raise and must not increase the row count."""
    from src.adapters.output.postgres_vector_adapter import PostgresVectorAdapter

    nkp_index = "NKP-INTEGRATION-TEST-UNIQUE"
    async with db_pool.acquire() as conn:
        await conn.execute(
            """
            INSERT INTO nkp_precedents (nkp_index, judicial_doctrine, actionable_recommendation)
            VALUES ($1, $2, $3)
            ON CONFLICT (nkp_index) DO NOTHING
            """,
            nkp_index, "Test doctrine", "Test recommendation"
        )

    cases = [RawCase(nkp_index=nkp_index, case_text="Some text", statute_source="")]
    scraper = make_mock_scraper(cases)
    llm = AsyncMock()
    llm.generate_structured_output.return_value = NKPExtraction(
        judicial_doctrine="Test doctrine", actionable_recommendation="Test recommendation"
    )
    vector = PostgresVectorAdapter(db_pool)
    service = PrecedentIngestionService(scraper=scraper, llm_port=llm, vector_port=vector, db_pool=db_pool)

    count = await service.run(limit=1)

    assert count == 1
    async with db_pool.acquire() as conn:
        n = await conn.fetchval(
            "SELECT COUNT(*) FROM nkp_precedents WHERE nkp_index = $1", nkp_index
        )
    assert n == 1

    async with db_pool.acquire() as conn:
        await conn.execute("DELETE FROM nkp_precedents WHERE nkp_index = $1", nkp_index)
