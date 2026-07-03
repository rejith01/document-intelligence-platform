import pytest
from uuid import uuid4

from app.repositories.document_fact import DocumentFactRepository
from app.models.document_fact import DocumentFact


@pytest.mark.asyncio
async def test_create_document_fact(session):
    repo = DocumentFactRepository(session)

    fact_obj = DocumentFact(
        document_id="doc1",
        document_version_id="ver1",
        workflow_run_id="run1",
        facts={"total": 100, "currency": "USD"},
    )

    fact = await repo.create(fact_obj)

    assert fact.id is not None
    assert fact.document_id == "doc1"
    assert fact.document_version_id == "ver1"
    assert fact.workflow_run_id == "run1"
    assert fact.facts["total"] == 100


@pytest.mark.asyncio
async def test_multiple_facts_allowed_for_same_document_version(session):
    repo = DocumentFactRepository(session)

    f1_obj = DocumentFact(
        document_id="doc1",
        document_version_id="ver1",
        workflow_run_id="run1",
        facts={"total": 100},
    )
    f1 = await repo.create(f1_obj)

    f2_obj = DocumentFact(
        document_id="doc1",
        document_version_id="ver1",
        workflow_run_id="run2",
        facts={"total": 200},
    )
    f2 = await repo.create(f2_obj)

    assert f1.id != f2.id


@pytest.mark.asyncio
async def test_document_fact_is_append_only(session):
    repo = DocumentFactRepository(session)

    fact_obj = DocumentFact(
        document_id="doc1",
        document_version_id="ver1",
        workflow_run_id="run1",
        facts={"total": 100},
    )
    fact = await repo.create(fact_obj)

    # Attempt update
    fact.facts["total"] = 999
    session.add(fact)

    with pytest.raises(RuntimeError):
        await session.commit()


@pytest.mark.asyncio
async def test_document_fact_cannot_be_deleted(session):
    repo = DocumentFactRepository(session)

    fact_obj = DocumentFact(
        document_id="doc1",
        document_version_id="ver1",
        workflow_run_id="run1",
        facts={"total": 100},
    )
    fact = await repo.create(fact_obj)

    await session.delete(fact)

    with pytest.raises(RuntimeError):
        await session.commit()
