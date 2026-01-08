from uuid import uuid4
from craft_classifier_agent import CraftClassifierAgent, AgentInput
from PIL import Image
import io

# Create a fake image (224x224 white)
img = Image.new('RGB', (224, 224), color='white')
buf = io.BytesIO()
img.save(buf, format='JPEG')
img_bytes = buf.getvalue()

agent = CraftClassifierAgent()
inp = AgentInput(image_id=uuid4(), image_data=img_bytes)

print("Running classification...")
out = agent.classify(inp)
print("\n--- Output ---")
print(f"Class: {out.predicted_class}")
print(f"Conf: {out.confidence_score}")
print(f"Decision: {out.decision_type}")
print(f"Reason: {out.decision_reason}")
