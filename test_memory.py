from agent.agent import DataScienceAgent


agent = DataScienceAgent()


session = "memory_test"


print("\n--- First Message ---")

response1 = agent.run(
    session_id=session,
    message="My dataset contains football match data."
)

print(response1["response"])


print("\n--- Second Message ---")

response2 = agent.run(
    session_id=session,
    message="What type of machine learning problem can I solve?"
)

print(response2["response"])