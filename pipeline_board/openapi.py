"""OpenAPI 3 specification for the Pipeline Status Board API."""

from __future__ import annotations

from typing import Any


def build_spec(version: str) -> dict[str, Any]:
    error_schema = {
        "type": "object",
        "properties": {
            "error": {
                "type": "object",
                "properties": {
                    "code": {"type": "string"},
                    "message": {"type": "string"},
                    "details": {
                        "type": "array",
                        "items": {
                            "type": "object",
                            "properties": {
                                "field": {"type": "string"},
                                "message": {"type": "string"},
                            },
                        },
                    },
                },
                "required": ["code", "message"],
            }
        },
        "required": ["error"],
    }
    pagination = {
        "type": "object",
        "properties": {
            "page": {"type": "integer"},
            "per_page": {"type": "integer"},
            "total": {"type": "integer"},
            "pages": {"type": "integer"},
        },
    }
    return {
        "openapi": "3.0.3",
        "info": {
            "title": "Pipeline Status Board API",
            "version": version,
            "description": (
                "Versioned REST API for services, builds, and deployments. "
                "Demo data is stored in SQLite and requires no external services."
            ),
        },
        "servers": [{"url": "/", "description": "Current host"}],
        "paths": {
            "/health": {
                "get": {
                    "tags": ["Health"],
                    "summary": "Enriched health check",
                    "responses": {"200": {"description": "Service is healthy"}},
                }
            },
            "/health/live": {
                "get": {
                    "tags": ["Health"],
                    "summary": "Liveness probe",
                    "responses": {"200": {"description": "Process is alive"}},
                }
            },
            "/health/ready": {
                "get": {
                    "tags": ["Health"],
                    "summary": "Readiness probe",
                    "responses": {
                        "200": {"description": "Service can accept traffic"},
                        "503": {"description": "Service is not ready"},
                    },
                }
            },
            "/api/v1/summary": {
                "get": {
                    "tags": ["Summary"],
                    "summary": "Dashboard summary counts",
                    "responses": {"200": {"description": "Summary payload"}},
                }
            },
            "/api/v1/services": {
                "get": {
                    "tags": ["Services"],
                    "summary": "List services",
                    "parameters": [
                        {"$ref": "#/components/parameters/Page"},
                        {"$ref": "#/components/parameters/PerPage"},
                        {
                            "name": "status",
                            "in": "query",
                            "schema": {"type": "string"},
                        },
                        {"name": "q", "in": "query", "schema": {"type": "string"}},
                    ],
                    "responses": {"200": {"description": "Paginated services"}},
                },
                "post": {
                    "tags": ["Services"],
                    "summary": "Create a service",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/ServiceInput"}
                            }
                        },
                    },
                    "responses": {
                        "201": {"description": "Service created"},
                        "400": {
                            "description": "Validation error",
                            "content": {"application/json": {"schema": error_schema}},
                        },
                        "409": {"description": "Slug already exists"},
                    },
                },
            },
            "/api/v1/services/{service_id}": {
                "get": {
                    "tags": ["Services"],
                    "summary": "Get a service",
                    "parameters": [{"$ref": "#/components/parameters/ServiceId"}],
                    "responses": {
                        "200": {"description": "Service"},
                        "404": {"description": "Not found"},
                    },
                }
            },
            "/api/v1/builds": {
                "get": {
                    "tags": ["Builds"],
                    "summary": "List builds",
                    "parameters": [
                        {"$ref": "#/components/parameters/Page"},
                        {"$ref": "#/components/parameters/PerPage"},
                        {"name": "status", "in": "query", "schema": {"type": "string"}},
                        {
                            "name": "service_id",
                            "in": "query",
                            "schema": {"type": "integer"},
                        },
                        {"name": "branch", "in": "query", "schema": {"type": "string"}},
                    ],
                    "responses": {"200": {"description": "Paginated builds"}},
                },
                "post": {
                    "tags": ["Builds"],
                    "summary": "Create a build",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/BuildInput"}
                            }
                        },
                    },
                    "responses": {
                        "201": {"description": "Build created"},
                        "400": {"description": "Validation error"},
                    },
                },
            },
            "/api/v1/builds/{build_id}": {
                "get": {
                    "tags": ["Builds"],
                    "summary": "Get a build",
                    "parameters": [{"$ref": "#/components/parameters/BuildId"}],
                    "responses": {
                        "200": {"description": "Build"},
                        "404": {"description": "Not found"},
                    },
                }
            },
            "/api/v1/deployments": {
                "get": {
                    "tags": ["Deployments"],
                    "summary": "List deployments",
                    "parameters": [
                        {"$ref": "#/components/parameters/Page"},
                        {"$ref": "#/components/parameters/PerPage"},
                        {
                            "name": "environment",
                            "in": "query",
                            "schema": {"type": "string"},
                        },
                        {"name": "status", "in": "query", "schema": {"type": "string"}},
                        {
                            "name": "service_id",
                            "in": "query",
                            "schema": {"type": "integer"},
                        },
                    ],
                    "responses": {"200": {"description": "Paginated deployments"}},
                },
                "post": {
                    "tags": ["Deployments"],
                    "summary": "Create a deployment",
                    "requestBody": {
                        "required": True,
                        "content": {
                            "application/json": {
                                "schema": {"$ref": "#/components/schemas/DeploymentInput"}
                            }
                        },
                    },
                    "responses": {
                        "201": {"description": "Deployment created"},
                        "400": {"description": "Validation error"},
                    },
                },
            },
            "/api/v1/deployments/{deployment_id}": {
                "get": {
                    "tags": ["Deployments"],
                    "summary": "Get a deployment",
                    "parameters": [{"$ref": "#/components/parameters/DeploymentId"}],
                    "responses": {
                        "200": {"description": "Deployment"},
                        "404": {"description": "Not found"},
                    },
                }
            },
        },
        "components": {
            "parameters": {
                "Page": {
                    "name": "page",
                    "in": "query",
                    "schema": {"type": "integer", "minimum": 1, "default": 1},
                },
                "PerPage": {
                    "name": "per_page",
                    "in": "query",
                    "schema": {
                        "type": "integer",
                        "minimum": 1,
                        "maximum": 100,
                        "default": 20,
                    },
                },
                "ServiceId": {
                    "name": "service_id",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "integer"},
                },
                "BuildId": {
                    "name": "build_id",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "integer"},
                },
                "DeploymentId": {
                    "name": "deployment_id",
                    "in": "path",
                    "required": True,
                    "schema": {"type": "integer"},
                },
            },
            "schemas": {
                "Error": error_schema,
                "Pagination": pagination,
                "ServiceInput": {
                    "type": "object",
                    "required": ["name", "slug"],
                    "properties": {
                        "name": {"type": "string"},
                        "slug": {"type": "string"},
                        "description": {"type": "string"},
                        "owner": {"type": "string"},
                        "status": {
                            "type": "string",
                            "enum": ["operational", "degraded", "down"],
                        },
                    },
                },
                "BuildInput": {
                    "type": "object",
                    "required": ["service_id", "commit_sha", "branch"],
                    "properties": {
                        "service_id": {"type": "integer"},
                        "commit_sha": {"type": "string"},
                        "branch": {"type": "string"},
                        "status": {
                            "type": "string",
                            "enum": ["queued", "running", "success", "failed"],
                        },
                        "triggered_by": {"type": "string"},
                    },
                },
                "DeploymentInput": {
                    "type": "object",
                    "required": ["service_id", "environment", "version"],
                    "properties": {
                        "service_id": {"type": "integer"},
                        "build_id": {"type": "integer"},
                        "environment": {
                            "type": "string",
                            "enum": ["staging", "production"],
                        },
                        "status": {
                            "type": "string",
                            "enum": ["pending", "success", "failed", "rolled_back"],
                        },
                        "version": {"type": "string"},
                        "deployed_by": {"type": "string"},
                    },
                },
            },
        },
    }
