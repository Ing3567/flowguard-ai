import os
os.environ["LITELLM_DROP_PARAMS"] = "true"
import crewai.llms.cache as _crewai_cache
_crewai_cache.mark_cache_breakpoint = lambda msg: msg
from dotenv import load_dotenv
load_dotenv()

from crewai import Agent, Task, Crew, Process, LLM

print("=== Test 1: สร้าง LLM ===")
llm = LLM(
    model=f"groq/llama-3.3-70b-versatile",
    api_key=os.environ.get("GROQ_API_KEY"),
    temperature=0.2,
)
print("✅ LLM OK")

print("\n=== Test 2: สร้าง Agent ===")
agent = Agent(
    role="Test Agent",
    goal="ทดสอบระบบ",
    backstory="คุณเป็น Agent ทดสอบ",
    llm=llm,
    verbose=False,
    allow_delegation=False,
)
print("✅ Agent OK")

print("\n=== Test 3: สร้าง Task ===")
task = Task(
    description="พูดว่า สวัสดี",
    expected_output="คำทักทาย",
    agent=agent,
)
print("✅ Task OK")

print("\n=== Test 4: สร้าง Crew (Sequential) ===")
try:
    crew = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.sequential,
        verbose=False,
    )
    print("✅ Crew OK")
except Exception as e:
    print(f"❌ Crew Error: {e}")
    print("ลอง Minimal...")
    crew = Crew(
        agents=[agent],
        tasks=[task],
    )
    print("✅ Crew Minimal OK")

print("\n=== Test 5: Kickoff ===")
try:
    result = crew.kickoff()
    print(f"✅ Result: {result}")
except Exception as e:
    print(f"❌ Kickoff Error: {e}")

print("\n=== Test 6: Hierarchical ===")
try:
    crew2 = Crew(
        agents=[agent],
        tasks=[task],
        process=Process.hierarchical,
        manager_llm=llm,
        verbose=False,
    )
    result2 = crew2.kickoff()
    print(f"✅ Hierarchical Result: {result2}")
except Exception as e:
    print(f"❌ Hierarchical Error: {e}")
    print("→ ใช้ Sequential แทน")