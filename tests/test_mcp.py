import sys
import unittest
from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from polish_studio.design import Brief, propose


class ProtocolTests(unittest.IsolatedAsyncioTestCase):
    async def test_stdio_tool_contract(self):
        params=StdioServerParameters(command=sys.executable,args=["-m","polish_studio"])
        async with stdio_client(params) as (read,write):
            async with ClientSession(read,write) as session:
                init=await session.initialize()
                self.assertEqual(init.serverInfo.name,"Polish Studio")
                tools=await session.list_tools()
                self.assertEqual({t.name for t in tools.tools},{"audit_design","propose_design","generate_css"})
                brief={"kind":"landing","mood":"warm","theme":"dark","density":"airy"}
                result=await session.call_tool("propose_design",{"brief":brief})
                self.assertFalse(result.isError)
                payload=result.structuredContent
                self.assertEqual(payload["audit"]["score"],100)
                self.assertIn("--ps-accent",payload["css"])
                audit=await session.call_tool("audit_design",{"tokens":payload["tokens"],"brief":brief})
                self.assertEqual(audit.structuredContent["score"],100)
                style=await session.call_tool("generate_css",{"tokens":payload["tokens"]})
                self.assertFalse(style.isError)
                self.assertEqual(style.structuredContent["css"],payload["css"])
                invalid=propose(Brief()).model_dump()
                invalid["accent"]="url(https://example.org)"
                error=await session.call_tool("generate_css",{"tokens":invalid})
                self.assertTrue(error.isError)
