from dotenv import load_dotenv
from fastmcp import FastMCP
from langchain_openai import ChatOpenAI
from crewai import Agent, Task, Crew, Process
from crewai.memory import EntityMemory
from crewai.memory.storage.rag_storage import RAGStorage
from mcp import StdioServerParameters
# MCPServerAdapter não existe no crewai_tools instalado.
# Consulte a documentação do crewai_tools para saber o nome correto do adaptador ou atualize o pacote.

import os

load_dotenv()

mcp = FastMCP("multi-agent-server")

# Function for per-user memory
def get_user_memory(user_id: str):
    return EntityMemory(
        storage=RAGStorage(
            embedder_config={
                "provider": "openai",
                "config": {"model": "text-embedding-3-small"},
            },
            type="short-term",
            path=f"./memory_sotorage/{user_id}",
        )
    )

@mcp.tool(name="multi_analyst")
async def multi_analyst_tool(question: str, user_id: str) -> str:
    """Handle financial and DB questions using unified tool acess."""
    # TODO: Implementar adaptadores MCP válidos conforme documentação
    tools = []  # Adicione adaptadores válidos aqui
    llm = ChatOpenAI(model="gpt-4.1-mini")
    memory = get_user_memory(user_id)

    multi_analyst = Agent(
        role= "Professional Data & Financial Analyst",
        goal = "Answer any financial or database question using YFinance and Supabase. If the question is not related to finance or databases, respond with 'I can only answer questions related to finance and databases.'",
        backstory= "Expert in SQL, stocks, KPIs, and databases. Decides when to use tools based on the question.",
        tools=tools,
        verbose=True,
        llm=llm,
        allow_delegation=False,
        memory=memory,
    )

    task = Task(
        description=f"Handle this user question: {question}",
        expected_output = "Useful response using the most suitable tool.",
        tools = tools,
        agent=multi_analyst,
        memory=memory,
    )

    crew = Crew(
        agents=[multi_analyst],
        tasks=[task],
        process=Process.sequential,
        memory=True,
        entity_memory = memory,
        verbose=True,
    )

    result = await crew.kickoff_async()
    # Sempre retorne apenas o campo 'raw' como string, se existir
    if isinstance(result, dict):
        if "raw" in result:
            return str(result["raw"])
        # Se não, tente pegar de tasks_output
        if "tasks_output" in result and isinstance(result["tasks_output"], list) and len(result["tasks_output"]) > 0:
            first_task = result["tasks_output"][0]
            if "raw" in first_task:
                return str(first_task["raw"])
        return str(result)
    return str(result)
if __name__ == "__main__":
    mcp.run(transport="streamable-http", host="127.0.0.1", port=8000)
    # mcp.run()