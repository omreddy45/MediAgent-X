import asyncio
from backend.agents.research_agent import ResearchAgent
from backend.agents.questioning_agent import QuestioningAgent

async def run_test():
    q_str = "Exactly how many days or weeks have you been experiencing these symptoms?"
    ans_str = "3 days"
    
    extra_notes = "I have a headache"
    extra_notes += f"\n\nFollow-up Answers:\n- Q: {q_str}\n  A: {ans_str}\n"
    
    context = {
        "symptoms": ["headache"],
        "medical_history": [],
        "current_medications": [],
        "allergies": [],
        "age_group": "adult",
        "additional_notes": extra_notes,
        "answered_questions": [q_str]
    }
    
    ra = ResearchAgent()
    await ra.run(context)
    
    print("Missing Data:", context.get("research_output", {}).get("missing_data"))
    
    qa = QuestioningAgent()
    await qa.run(context)
    
    print("Question Output:", context.get("question_output"))

if __name__ == "__main__":
    asyncio.run(run_test())
