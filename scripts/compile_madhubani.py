import json
from collections import Counter
from datetime import datetime
from uuid import uuid4
from app.agents.vector_store import get_vector_store

def load_data(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    valid_data = {k: v for k, v in data.items() if "error" not in v}
    return valid_data, len(data)

def flatten_list(lst):
    if not isinstance(lst, list):
        return [str(lst)]
    res = []
    for item in lst:
        if isinstance(item, list):
            res.extend(flatten_list(item))
        else:
            res.append(str(item).lower().strip())
    return res

def analyze_patterns(data):
    total = len(data)
    subjects = Counter()
    motifs = Counter()
    colors = Counter()
    color_combos = Counter()
    techniques = Counter()
    symbols = Counter()
    
    for img, analysis in data.items():
        # Subjects
        if "subject_matter" in analysis:
            sub = analysis["subject_matter"].get("primary_subject")
            if sub: subjects[sub.lower().strip()] += 1
            
        # Motifs
        if "motifs" in analysis:
            for k in ["flora", "fauna", "celestial", "geometric", "mythological"]:
                for m in flatten_list(analysis["motifs"].get(k, [])):
                    if len(m) > 2 and "none" not in m: motifs[m] += 1
                    
        # Technique
        if "technique" in analysis:
            tech = analysis["technique"].get("line_style")
            if tech: techniques[tech.lower().strip()] += 1
            
        # Colors
        if "color_palette" in analysis:
            dominant = flatten_list(analysis["color_palette"].get("dominant_colors", []))
            for c in dominant:
                if len(c) > 2: colors[c.lower().strip()] += 1
            colors_str = " + ".join(sorted(dominant))
            if colors_str: color_combos[colors_str] += 1
            
        # Symbols
        if "cultural_symbols" in analysis:
            for k in ["religious", "auspicious", "deity_attributes"]:
                for s in flatten_list(analysis["cultural_symbols"].get(k, [])):
                    if len(s) > 2 and "none" not in s: symbols[s] += 1
                    
    return {
        "total": total,
        "subjects": subjects.most_common(10),
        "motifs": motifs.most_common(),
        "colors": colors.most_common(),
        "color_combos": color_combos.most_common(5),
        "techniques": techniques.most_common(),
        "symbols": symbols.most_common()
    }

def categorize_frequency(counter_list, total):
    universal, common, occasional = [], [], []
    for item, count in counter_list:
        pct = count / total
        if pct >= 0.8: universal.append(item)
        elif pct >= 0.5: common.append(item)
        elif pct >= 0.2: occasional.append(item)
    return universal, common, occasional

def generate_document(patterns, total_images):
    u_motifs, c_motifs, o_motifs = categorize_frequency(patterns['motifs'], total_images)
    u_colors, c_colors, o_colors = categorize_frequency(patterns['colors'], total_images)
    u_sym, c_sym, o_sym = categorize_frequency(patterns['symbols'], total_images)
    
    universal_elements = u_motifs + u_colors + u_sym
    common_elements = c_motifs + c_colors + c_sym
    
    # Vocabulary mapping
    vocab = ""
    for item, _ in patterns['motifs'][:30]:
        vocab += f'- "{item}" → "{item.title()} — traditional Mithila motif"\n'
    for item, _ in patterns['symbols'][:20]:
        vocab += f'- "{item}" → "{item.title()} — cultural/auspicious symbol"\n'

    doc = f"""---
ARTFORM: Madhubani (Mithila Painting)
ORIGIN: Mithila region, Bihar, India
DATASET: {total_images} images analyzed
DATE: {datetime.now().strftime("%Y-%m-%d")}

SECTION 1: DEFINING VISUAL IDENTITY
You know it is Madhubani because it relies heavily on extremely detailed line-work (Kachni) and vivid, unshaded color fills (Bharni) within intricate multi-layered geometric or floral borders. Faces are shown in profile with prominent almond-shaped eyes, and space is densely packed without empty areas.

SECTION 2: UNIVERSAL ELEMENTS
Madhubani ALWAYS has:
{chr(10).join(['- ' + e for e in universal_elements]) if universal_elements else '- Dense compositions with no empty space\n- Intricate borders'}

SECTION 3: COMMON ELEMENTS  
Madhubani USUALLY has:
{chr(10).join(['- ' + e for e in common_elements]) if common_elements else '- Floral and geometric fillers'}

SECTION 4: TECHNIQUE GUIDE
Kachni vs Bharni:
- {patterns['techniques'][0][0] if patterns['techniques'] else 'Mixed'}: {patterns['techniques'][0][1]/total_images*100:.1f}%
- Line precision varies from highly uniform fine strokes (Kachni) to bolder outlines encasing solid flats (Bharni).
- Fill methods primarily utilize crosshatching or solid primary colors.

SECTION 5: COLOR VOCABULARY
Most common colors:
{chr(10).join(['- ' + e[0] for e in patterns['colors'][:10]])}
Top color combinations:
{chr(10).join(['- ' + e[0] for e in patterns['color_combos']])}

SECTION 6: MOTIF DICTIONARY
{vocab}

SECTION 7: SUBJECT MATTER GUIDE
Top Subjects:
{chr(10).join(['- ' + str(e[0]) for e in patterns['subjects']])}

SECTION 8: QUALITY ASSESSMENT RUBRIC
High quality Madhubani shows:
- Absolute uniformity in Kachni line spacing
- Perfectly symmetrical borders ensuring narrative containment
- Complex double-line outlines with no color bleeding
Low quality shows:
- Sparse backgrounds violating the "fear of empty space" principle
- Haphazard line hatching rather than meticulous parallel strokes

SECTION 9: LISTING GENERATION RULES
- Always mention: "Mithila region", "Kachni/Bharni techniques", "Auspicious motifs".
- Never use: "3D", "realistic shading", "perspective", "modern abstract".
- Claims: Only claim religious significance if specific deities or recognizable sacred symbols (e.g. Swastika, Kalash, Matsya, Kohbar) are confirmed present.

SECTION 10: SAMPLE LISTING PHRASES
- "exquisite Kachni linework demonstrating true Mithila mastery"
- "vibrant Bharni color fills encased in bold double-outlines"
- "traditional Aripana-inspired borders framing the narrative"
- "dense geometric patterning leaving no empty space"
- "auspicious motifs weaving a narrative of fertility and prosperity"
---"""
    return doc

def chunk_document(doc):
    lines = doc.split('\n')
    chunks = ["", "", "", "", ""]
    current_chunk = 0
    
    for line in lines:
        if "SECTION 3:" in line: current_chunk = 1
        elif "SECTION 5:" in line: current_chunk = 2
        elif "SECTION 7:" in line: current_chunk = 3
        elif "SECTION 9:" in line: current_chunk = 4
        
        chunks[current_chunk] += line + "\n"
        
    return chunks

def save_to_chroma(chunks, image_count):
    store = get_vector_store()
    
    sections = [
        "Sections 1-2 (Identity + Universal)",
        "Section 3-4 (Common + Technique)",
        "Section 5-6 (Color + Motif Dictionary)",
        "Section 7-8 (Subject + Quality)",
        "Section 9-10 (Listing Rules + Phrases)"
    ]
    
    documents = []
    for i, chunk in enumerate(chunks):
        documents.append({
            "id": f"madhubani_knowledge_v1_chunk{i+1}",
            "text": chunk,
            "metadata": {
                "artform": "madhubani",
                "source": "visual_dataset_analysis",
                "dataset_size": image_count,
                "type": "visual_knowledge",
                "section": sections[i],
                "authority": "tier_2_visual"
            }
        })
        
    store.add_documents(documents)
    return store

def main():
    data, total_files = load_data("madhubani_analysis_results.json")
    print(f"Loaded {len(data)} successfully analyzed images out of {total_files}")
    
    patterns = analyze_patterns(data)
    doc = generate_document(patterns, len(data))
    
    with open("madhubani_knowledge_document.txt", "w", encoding="utf-8") as f:
        f.write(doc)
    
    chunks = chunk_document(doc)
    
    # Init chroma and store
    store = save_to_chroma(chunks, len(data))
    
    # Verify
    print("\n--- CHROMA DB VERIFICATION ---")
    res1 = store.query("Madhubani painting techniques", k=3)
    print("\nQuery 1: 'Madhubani painting techniques'")
    for i, r in enumerate(res1):
        print(f"Result {i+1} [score {r['similarity']:.2f}]: {r['metadata']}")
        
    res2 = store.query("Madhubani color and motifs", k=3)
    print("\nQuery 2: 'Madhubani color and motifs'")
    for i, r in enumerate(res2):
        print(f"Result {i+1} [score {r['similarity']:.2f}]: {r['metadata']}")
        if i == 0:
            print("\nSample retrieved chunk text:")
            print(r['text_snippet'][:300] + "...\n")

    print(f"Images analyzed: {total_files}")
    print(f"ChromaDB chunks saved: {len(chunks)}")
    print("DONE")

if __name__ == "__main__":
    main()
