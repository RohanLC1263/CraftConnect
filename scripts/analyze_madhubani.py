import asyncio
import json
import base64
import os
import time
from pathlib import Path
import boto3
from botocore.exceptions import ClientError, BotoCoreError

MODEL_ID = "amazon.nova-lite-v1:0"
BEDROCK_REGION = "us-east-1"
IMAGE_DIR = Path(r"D:\Projects\CraftConnect\paintings_v1\active\MADHUBANI")

# Ensure boto3 uses the correct environment variables if present, or existing profile
bedrock_client = boto3.client("bedrock-runtime", region_name=BEDROCK_REGION)

ANALYSIS_PROMPT = """You are an expert visual AI analyst building a knowledge base for Madhubani art.
Analyze this painting carefully. Extract the following visual elements and cultural markers required for product listings:

Return ONLY a valid JSON object matching exactly this schema:
{
  "subject_matter": {
    "primary_subject": "<deity, animal, nature, geometric, scene>",
    "specific_figures": ["<list explicitly identified figures>"],
    "narrative": "<story or scene depicted>"
  },
  "composition": {
    "layout": "<central figure, border, mandala, narrative panels>",
    "symmetry": "<bilateral, radial, none>",
    "use_of_space": "<dense or sparse>",
    "border_style": "<single/double/triple line, decorative, geometric, none>"
  },
  "motifs": {
    "flora": ["<list flora: lotus, bamboo, banana tree, vine, etc>"],
    "fauna": ["<list fauna: fish, peacock, elephant, parrot, turtle, snake>"],
    "celestial": ["<sun, moon, stars>"],
    "geometric": ["<diamond, triangle, circle, dot patterns>"],
    "human_divine": ["<general description of human/divine figures>"],
    "mythological": ["<mythological symbols>"]
  },
  "technique": {
    "line_style": "<fine/kachni, bold/bharni, outline only, filled>",
    "fill_method": "<solid color, crosshatch, dot fill, line fill, empty>",
    "line_consistency": "<uniform or varied>",
    "brushwork": "<characteristics of brushwork>"
  },
  "color_palette": {
    "dominant_colors": ["<colors>"],
    "background_color": "<color>",
    "outline_color": "<typically black, brown, etc>",
    "color_relationships": "<natural earth tones vs bright colors>",
    "traditional_colors_present": ["<red, black, yellow, green, blue, white, orange, pink>"]
  },
  "cultural_symbols": {
    "religious": ["<Om, Swastika, Kalash, Diya>"],
    "auspicious": ["<Ashtadal, Aripana, Kohbar>"],
    "deity_attributes": ["<weapons, vehicles, mudras, ornaments>"],
    "context": "<ritual or festival setting>"
  },
  "quality_indicators": {
    "line_precision": <integer 1-5>,
    "compositional_balance": <integer 1-5>,
    "color_harmony": <integer 1-5>,
    "motif_detail": <integer 1-5>,
    "overall": <integer 1-5>
  }
}
Return ONLY the JSON. No markdown, no explanation.
"""

def extract_json_from_response(raw_response: str) -> dict:
    try:
        return json.loads(raw_response.strip())
    except Exception:
        text = raw_response.strip()
        if "```json" in text:
            try:
                json_str = text.split("```json")[1].split("```")[0].strip()
                return json.loads(json_str)
            except Exception:
                pass
        start = text.find("{")
        end = text.rfind("}") + 1
        if start != -1 and end != 0:
            try:
                return json.loads(text[start:end])
            except Exception:
                pass
    return None

async def call_nova_lite(image_path: Path, semaphore: asyncio.Semaphore) -> tuple:
    async with semaphore:
        try:
            format_map = {".jpg": "jpeg", ".jpeg": "jpeg", ".png": "png", ".webp": "webp"}
            image_format = format_map.get(image_path.suffix.lower(), "jpeg")
            
            with open(image_path, "rb") as f:
                image_bytes = f.read()
                
            request_body = {
                "messages": [{
                    "role": "user",
                    "content": [
                        {"image": {"format": image_format, "source": {"bytes": base64.b64encode(image_bytes).decode("utf-8")}}},
                        {"text": ANALYSIS_PROMPT}
                    ]
                }],
                "inferenceConfig": {"maxTokens": 2048, "temperature": 0.1}
            }
            
            loop = asyncio.get_event_loop()
            response = await loop.run_in_executor(
                None,
                lambda: bedrock_client.invoke_model(
                    modelId=MODEL_ID,
                    body=json.dumps(request_body),
                    contentType="application/json",
                    accept="application/json"
                )
            )
            
            response_body = json.loads(response["body"].read().decode("utf-8"))
            result_text = ""
            if "output" in response_body:
                content = response_body["output"].get("message", {}).get("content", [])
                for block in content:
                    if "text" in block:
                        result_text += block["text"]
            
            parsed = extract_json_from_response(result_text)
            if not parsed:
                print(f"Failed to parse JSON for {image_path.name}")
                return (image_path.name, {"error": "JSON parse failed", "raw": result_text})
                
            return (image_path.name, parsed)
            
        except Exception as e:
            print(f"Error analyzing {image_path.name}: {e}")
            return (image_path.name, {"error": str(e)})

async def main():
    images = list(IMAGE_DIR.glob("*.*"))
    print(f"Found {len(images)} images in {IMAGE_DIR}. Starting analysis...")
    
    # Process 10 images concurrently
    semaphore = asyncio.Semaphore(10)
    tasks = [call_nova_lite(img, semaphore) for img in images]
    
    results = {}
    for i, fut in enumerate(asyncio.as_completed(tasks)):
        name, res = await fut
        results[name] = res
        print(f"Completed {i+1}/{len(images)}: {name}")
        
    with open("madhubani_analysis_results.json", "w", encoding="utf-8") as f:
        json.dump(results, f, indent=2)
        
    print(f"Analysis saved to madhubani_analysis_results.json")

if __name__ == "__main__":
    start = time.time()
    asyncio.run(main())
    print(f"Finished in {time.time()-start:.2f} seconds")
