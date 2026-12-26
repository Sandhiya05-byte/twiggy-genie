import httpx
import pytest
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

from backend.app.main import app
from tests.conftest import create_token


@pytest.mark.asyncio
async def test_official_mcp_client_lists_exact_typed_tools_and_uses_bearer(client):
    token = create_token(client, allergens=["peanut"])

    def httpx_client_factory(headers=None, timeout=None, auth=None):
        return httpx.AsyncClient(
            transport=httpx.ASGITransport(app=app),
            base_url="http://localhost",
            headers=headers,
            timeout=timeout,
            auth=auth,
        )

    async with streamablehttp_client(
        "http://localhost/mcp",
        headers={"Authorization": f"Bearer {token}"},
        httpx_client_factory=httpx_client_factory,
    ) as (read_stream, write_stream, _session_id):
        async with ClientSession(read_stream, write_stream) as session:
            await session.initialize()
            result = await session.list_tools()
            names = {tool.name for tool in result.tools}
            assert names == {
                "search_restaurants", "get_menu", "add_to_cart", "view_cart",
                "preview_order", "place_order", "track_order", "cancel_order",
            }
            assert all(tool.inputSchema for tool in result.tools)
            assert all(tool.outputSchema for tool in result.tools)
            search = await session.call_tool("search_restaurants", {})
            assert not search.isError
            menu = await session.call_tool("get_menu", {"restaurant_id": "R001"})
            assert not menu.isError
            added = await session.call_tool("add_to_cart", {"dish_id": "D0001", "quantity": 1})
            assert not added.isError
            viewed = await session.call_tool("view_cart", {})
            assert not viewed.isError
            preview = await session.call_tool("preview_order", {})
            assert not preview.isError
            confirmation_id = preview.structuredContent["confirmation_id"]
            rejected = await session.call_tool(
                "place_order", {"confirmation_id": confirmation_id, "user_confirmed": False}
            )
            assert rejected.isError
            placed = await session.call_tool(
                "place_order", {"confirmation_id": confirmation_id, "user_confirmed": True}
            )
            assert not placed.isError
            order_id = placed.structuredContent["order_id"]
            tracked = await session.call_tool("track_order", {"order_id": order_id})
            assert not tracked.isError
            cancelled = await session.call_tool("cancel_order", {"order_id": order_id})
            assert not cancelled.isError


def test_mcp_requires_valid_bearer_token(client):
    assert client.get("/mcp").status_code == 401
    assert client.get("/mcp", headers={"Authorization": "Bearer invalid"}).status_code == 401

