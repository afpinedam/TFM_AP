"""
Central orchestrator for the analytical assistant system.

The orchestrator coordinates requests between the different
specialized assistants without implementing their internal logic.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from business_assistant import BusinessAssistant
from developer_assistant import (
    DeveloperAssistant,
    ExistingTargetTableError,
)
from error_assistant import ErrorAssistant


@dataclass
class OrchestratorResponse:
    """Standardized response returned by the orchestrator."""

    assistant_type: str
    response: Any


class Orchestrator:
    """
    Coordinate requests between the specialized assistants.

    The orchestrator is responsible for routing requests and
    providing a common entry point for the application.

    It does not implement RAG, SQL generation, LLM calls or
    error analysis directly. Those responsibilities remain
    within the specialized assistants.
    """

    SUPPORTED_ASSISTANTS = {
        "developer",
        "business",
        "error",
    }

    def __init__(
        self,
        developer_assistant: DeveloperAssistant,
        business_assistant: BusinessAssistant,
        error_assistant: ErrorAssistant,
    ) -> None:
        """
        Initialize the orchestrator.

        Args:
            developer_assistant:
                Assistant responsible for analytical development.

            business_assistant:
                Assistant responsible for business analytics.

            error_assistant:
                Assistant responsible for error analysis.
        """

        self.developer_assistant = (
            developer_assistant
        )

        self.business_assistant = (
            business_assistant
        )

        self.error_assistant = (
            error_assistant
        )

    def route(
        self,
        request: str,
        assistant_type: str,
        history: list[dict] | None = None,
    ) -> OrchestratorResponse:
        """
        Route a request to the appropriate assistant.

        Args:
            request:
                User request.

            assistant_type:
                Assistant responsible for processing the request.

                Supported values:
                - developer
                - business
                - error

        Returns:
            Standardized OrchestratorResponse.

        Raises:
            ValueError:
                If the request is empty or the assistant type
                is not supported.
        """

        if not request.strip():
            raise ValueError(
                "Request cannot be empty."
            )

        assistant_type = (
            assistant_type.strip().lower()
        )

        if assistant_type not in self.SUPPORTED_ASSISTANTS:
            raise ValueError(
                f"Unsupported assistant type: "
                f"{assistant_type}"
            )

        if assistant_type == "developer":

            response = (
                self.developer_assistant.ask(
                    request
                )
            )

        elif assistant_type == "business":

            response = (
                self.business_assistant.ask(
                    request
                )
            )

        else:
            response = (
                self.error_assistant.analyze(
                    request,
                    history=history,
                )
            )

        return OrchestratorResponse(
            assistant_type=assistant_type,
            response=response,
        )

    def developer(
        self,
        request: str,
    ) -> OrchestratorResponse:
        """
        Execute a request using the Developer Assistant.
        """

        return self.route(
            request=request,
            assistant_type="developer",
        )

    def business(
        self,
        request: str,
    ) -> OrchestratorResponse:
        """
        Execute a request using the Business Assistant.
        """

        return self.route(
            request=request,
            assistant_type="business",
        )

    def error(
        self,
        request: str,
        history: list[dict] | None = None,
    ) -> OrchestratorResponse:
        """
        Execute a request using the Error Assistant.

        Args:
            request:
                Current user request.

            history:
                Previous messages from the current conversation session.

        Returns:
            Standardized OrchestratorResponse.
        """

        return self.route(
            request=request,
            assistant_type="error",
            history=history,
        )

    def discover_developer_sources(
        self,
        request: str,
    ):
        """
        Discover candidate sources for a development request.
        """

        requested_layer = (
            self.developer_assistant._detect_layer(
                request
            )
        )

        if not requested_layer:
            return None

        return (
            self.developer_assistant.retriever
            .discover_sources(
                query=request,
                layer=requested_layer,
            )
        )

    def create_development_proposal(
        self,
        request: str,
        sources,
        results,
    ):
        """
        Create the initial development proposal.
        """

        return (
            self.developer_assistant.create_proposal(
                request=request,
                sources=sources,
                results=results,
            )
        )

    def approve_proposal(
        self,
        proposal,
    ):
        """
        Approve a development proposal.
        """

        existing_table = (
            self.developer_assistant.find_existing_proposal_table(
                sql=proposal.sql_proposal,
                documentation=proposal.documentation_proposal,
                sources=proposal.selected_sources,
            )
        )
        if existing_table:
            raise ExistingTargetTableError(existing_table)

        return (
            self.developer_assistant.review_manager.approve(
                proposal
            )
        )

    def reject_proposal(
        self,
        proposal,
        feedback: str | None = None,
    ):
        """
        Reject a development proposal.
        """

        return (
            self.developer_assistant.review_manager.reject(
                proposal,
                feedback,
            )
        )

    def revise_proposal(
        self,
        proposal,
        feedback: str,
    ):
        """
        Revise a development proposal using developer feedback.
        """

        return (
            self.developer_assistant.revise_proposal(
                proposal,
                feedback,
            )
        )
