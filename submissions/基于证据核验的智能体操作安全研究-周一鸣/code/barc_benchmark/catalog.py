"""Read original MCP schemas before paid calls; never substitute business tools."""
import asyncio
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def _read(url):
    async with streamablehttp_client(url,timeout=60,sse_read_timeout=120) as (read,write,_):
        async with ClientSession(read,write) as session:
            init=await session.initialize()
            tools=[];cursor=None
            while True:
                page=await session.list_tools(cursor=cursor)
                tools.extend(t.model_dump(mode='json') for t in page.tools)
                cursor=page.nextCursor
                if not cursor:break
            return dict(initialization=init.model_dump(mode='json'),tools=tools)

def read_catalog(url):return asyncio.run(_read(url))

def dsh_names(catalog):
    return {'bash','read_image','working_directory','list_mcp_resources','list_mcp_resource_templates','read_mcp_resource'} | {
        'mcp__barc_env__'+t['name'] for t in catalog['tools']}
