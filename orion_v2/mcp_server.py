"""Optional read-only local MCP tools. No approval or recovery tools."""
from mcp.server.fastmcp import FastMCP
from .engine import diagnose,retrieve
mcp=FastMCP("ORION research")
@mcp.tool()
def historical_incidents(logs:list[str])->list[dict]:
    """Search the fictional runbook corpus."""
    return retrieve(logs)
@mcp.tool()
def analyze_demo_incident(service:str,logs:list[str],metrics:dict[str,float])->dict:
    """Return a proposed diagnosis only. Does not execute or approve anything."""
    return diagnose({"service":service,"logs":logs,"metrics":metrics})
if __name__=="__main__":mcp.run(transport="stdio")
