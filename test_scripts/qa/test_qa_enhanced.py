"""Enhanced pytest-django tests for Bootcamp's Q&A module.

Run from target_app/bootcamp:
    pytest ../../test_scripts/qa/test_qa_enhanced.py --ds=config.settings.test -q

The suite focuses on the course deliverable's detailed design scope:
equivalence partitioning, boundary value analysis, decision-table coverage,
state-transition coverage, and risk-driven permission checks.
"""

import pytest
from django.contrib.auth import get_user_model
from django.urls import reverse

from bootcamp.qa.models import Answer, Question, Vote


pytestmark = pytest.mark.django_db


@pytest.fixture
def users():
    User = get_user_model()
    owner = User.objects.create_user(username="owner", email="owner@example.com", password="password")
    responder = User.objects.create_user(username="responder", email="responder@example.com", password="password")
    outsider = User.objects.create_user(username="outsider", email="outsider@example.com", password="password")
    return owner, responder, outsider


@pytest.fixture
def logged_clients(client, users):
    owner, responder, outsider = users
    owner_client = client
    assert owner_client.login(username="owner", password="password")

    from django.test import Client

    responder_client = Client()
    outsider_client = Client()
    assert responder_client.login(username="responder", password="password")
    assert outsider_client.login(username="outsider", password="password")
    return owner_client, responder_client, outsider_client


@pytest.fixture
def question(users):
    owner, _, _ = users
    return Question.objects.create(
        user=owner,
        title="How should integration tests be structured?",
        content="We need a repeatable test strategy for the project.",
        status=Question.OPEN,
        tags="testing, django",
    )


@pytest.fixture
def answer(users, question):
    _, responder, _ = users
    return Answer.objects.create(
        user=responder,
        question=question,
        content="Use pytest-django fixtures and explicit traceability IDs.",
    )


def ajax_post(client, url_name, data):
    return client.post(reverse(url_name), data, HTTP_X_REQUESTED_WITH="XMLHttpRequest")


def test_create_question_valid_equivalence_class(logged_clients):
    owner_client, _, _ = logged_clients
    before = Question.objects.count()

    response = owner_client.post(
        reverse("qa:ask_question"),
        {
            "title": "A valid Q&A module question",
            "content": "Valid body content for the question.",
            "status": Question.OPEN,
            "tags": "qa, valid",
        },
    )

    assert response.status_code == 302
    assert Question.objects.count() == before + 1
    created = Question.objects.first()
    assert created.title == "A valid Q&A module question"
    assert created.user.username == "owner"


def test_create_question_empty_title_invalid_equivalence_class(logged_clients):
    owner_client, _, _ = logged_clients
    before = Question.objects.count()

    response = owner_client.post(
        reverse("qa:ask_question"),
        {
            "title": "",
            "content": "Content exists but title is missing.",
            "status": Question.OPEN,
            "tags": "qa",
        },
    )

    assert response.status_code == 200
    assert Question.objects.count() == before
    assert "title" in response.context["form"].errors


@pytest.mark.parametrize("length, should_create", [(1, True), (200, True), (201, False)])
def test_question_title_boundary_values(logged_clients, length, should_create):
    owner_client, _, _ = logged_clients
    before = Question.objects.count()

    response = owner_client.post(
        reverse("qa:ask_question"),
        {
            "title": "T" * length,
            "content": "Boundary value content.",
            "status": Question.OPEN,
            "tags": "boundary",
        },
    )

    if should_create:
        assert response.status_code == 302
        assert Question.objects.count() == before + 1
    else:
        assert response.status_code == 200
        assert Question.objects.count() == before
        assert "title" in response.context["form"].errors


def test_unanswered_and_answered_list_filters(logged_clients, question, answer):
    owner_client, _, _ = logged_clients
    answered_question = Question.objects.create(
        user=question.user,
        title="Question with accepted answer",
        content="This question has already been answered.",
        status=Question.OPEN,
        has_answer=True,
        tags="answered",
    )

    unanswered_response = owner_client.get(reverse("qa:index_noans"))
    answered_response = owner_client.get(reverse("qa:index_ans"))

    unanswered_items = list(unanswered_response.context["questions"])
    answered_items = list(answered_response.context["questions"])
    assert question in unanswered_items
    assert answered_question not in unanswered_items
    assert answered_question in answered_items


def test_login_required_for_question_list(client):
    response = client.get(reverse("qa:index_all"))

    assert response.status_code == 302
    assert "/accounts/login/" in response["Location"]


def test_create_answer_valid_equivalence_class(logged_clients, question):
    _, responder_client, _ = logged_clients
    before = Answer.objects.count()

    response = responder_client.post(
        reverse("qa:propose_answer", kwargs={"question_id": question.id}),
        {"content": "A valid answer from another authenticated user."},
    )

    assert response.status_code == 302
    assert Answer.objects.count() == before + 1
    created = Answer.objects.first()
    assert created.question == question
    assert created.user.username == "responder"


def test_non_ajax_question_vote_is_rejected(logged_clients, question):
    _, responder_client, _ = logged_clients

    response = responder_client.post(reverse("qa:question_vote"), {"value": "U", "question": question.id})

    assert response.status_code == 400


def test_get_question_vote_method_not_allowed(logged_clients, question):
    _, responder_client, _ = logged_clients

    response = responder_client.get(
        reverse("qa:question_vote"),
        {"value": "U", "question": question.id},
        HTTP_X_REQUESTED_WITH="XMLHttpRequest",
    )

    assert response.status_code == 405


def test_question_owner_cannot_vote_own_question(logged_clients, question):
    owner_client, _, _ = logged_clients

    response = ajax_post(owner_client, "qa:question_vote", {"value": "U", "question": question.id})

    assert response.status_code == 200
    assert response.json()["is_owner"] is True
    question.refresh_from_db()
    assert question.total_votes == 0
    assert Vote.objects.count() == 0


def test_non_owner_upvote_and_downvote_updates_single_vote(logged_clients, question):
    _, responder_client, _ = logged_clients

    up_response = ajax_post(responder_client, "qa:question_vote", {"value": "U", "question": question.id})
    question.refresh_from_db()
    assert up_response.status_code == 200
    assert up_response.json()["votes"] == 1
    assert question.total_votes == 1
    assert Vote.objects.count() == 1

    down_response = ajax_post(responder_client, "qa:question_vote", {"value": "D", "question": question.id})
    question.refresh_from_db()
    assert down_response.status_code == 200
    assert down_response.json()["votes"] == -1
    assert question.total_votes == -1
    assert Vote.objects.count() == 1


def test_answer_owner_cannot_vote_own_answer(logged_clients, answer):
    _, responder_client, _ = logged_clients

    response = ajax_post(responder_client, "qa:answer_vote", {"value": "U", "answer": answer.uuid_id})

    assert response.status_code == 200
    assert response.json()["is_owner"] is True
    answer.refresh_from_db()
    assert answer.total_votes == 0


def test_non_owner_answer_vote_updates_score(logged_clients, answer):
    _, _, outsider_client = logged_clients

    response = ajax_post(outsider_client, "qa:answer_vote", {"value": "U", "answer": answer.uuid_id})

    assert response.status_code == 200
    answer.refresh_from_db()
    assert response.json()["votes"] == 1
    assert answer.total_votes == 1


def test_accept_answer_state_transition(logged_clients, question, answer, users):
    owner_client, _, _ = logged_clients
    _, responder, _ = users
    second_answer = Answer.objects.create(
        user=responder,
        question=question,
        content="A second answer that can replace the accepted answer.",
    )

    first_response = ajax_post(owner_client, "qa:accept_answer", {"answer": answer.uuid_id})
    question.refresh_from_db()
    answer.refresh_from_db()
    second_answer.refresh_from_db()
    assert first_response.status_code == 200
    assert question.has_answer is True
    assert answer.is_answer is True
    assert second_answer.is_answer is False

    second_response = ajax_post(owner_client, "qa:accept_answer", {"answer": second_answer.uuid_id})
    answer.refresh_from_db()
    second_answer.refresh_from_db()
    assert second_response.status_code == 200
    assert answer.is_answer is False
    assert second_answer.is_answer is True


@pytest.mark.xfail(reason="Bootcamp baseline does not restrict accept_answer to the question owner; R-004 improvement evidence.")
def test_non_owner_cannot_accept_answer_security_expectation(logged_clients, question, answer):
    _, _, outsider_client = logged_clients

    response = ajax_post(outsider_client, "qa:accept_answer", {"answer": answer.uuid_id})

    assert response.status_code in (403, 404)
    answer.refresh_from_db()
    question.refresh_from_db()
    assert answer.is_answer is False
    assert question.has_answer is False


@pytest.mark.xfail(reason="Bootcamp baseline treats any non-U vote value as a downvote; R-005 improvement evidence.")
def test_invalid_vote_value_is_rejected(logged_clients, question):
    _, responder_client, _ = logged_clients

    response = ajax_post(responder_client, "qa:question_vote", {"value": "INVALID", "question": question.id})

    assert response.status_code == 400
    question.refresh_from_db()
    assert question.total_votes == 0
    assert Vote.objects.count() == 0
