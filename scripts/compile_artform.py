"""
Generalized artform knowledge compiler.
Usage: python scripts/compile_artform.py ARTFORM_NAME

Reads {artform}_analysis_results.json, generates a knowledge document,
chunks it, and saves to ChromaDB.
"""
from dotenv import load_dotenv
load_dotenv()

import json
import sys
from collections import Counter
from datetime import datetime
from pathlib import Path

sys.path.insert(0, ".")
from app.agents.vector_store import get_vector_store


# ── Artform-specific knowledge templates ──
ARTFORM_IDENTITY = {
    "warli": {
        "full_name": "Warli (Tribal art of Maharashtra)",
        "origin": "Warli tribe, Thane district, Maharashtra, India",
        "identity": (
            "You know it is Warli because it uses simple geometric shapes — "
            "triangles, circles, and squares — to form stick-like human figures "
            "on a mud-brown or dark background. Figures are always white, "
            "arranged in repetitive communal scenes (Tarpa dance, farming, "
            "hunting). There is no perspective or shading — pure 2D flat "
            "pictographic language."
        ),
        "techniques": "White rice paste on mud/cow-dung wash walls. Bamboo stick brush.",
        "listing_rules": [
            'Always mention: "Warli tribal art", "Maharashtra", "geometric pictography".',
            'Never use: "realistic", "portrait", "3D", "shading", "perspective".',
            'Claims: Only claim specific ritual significance if confirmed.',
        ],
        "sample_phrases": [
            '"rhythmic Tarpa dance circle celebrating community bonding"',
            '"minimalist geometric figures — triangle bodies joined at tips"',
            '"earthy mud-brown canvas with pristine white rice-paste figures"',
            '"ancient pictographic storytelling of daily tribal life"',
            '"rows of dancing figures circling the sacred Tarpa player"',
        ],
    },
    "gond": {
        "full_name": "Gond (Pardhan Gond tribal art of Madhya Pradesh)",
        "origin": "Gond tribe, Madhya Pradesh, India",
        "identity": (
            "You know it is Gond because it transforms animals and nature "
            "into intricate dot-and-dash filled patterns. Each creature is "
            "built from tiny repetitive marks — dots, dashes, fish-scale "
            "patterns — creating radiating texture inside bold black outlines. "
            "Bright saturated colors on white or cream backgrounds."
        ),
        "techniques": "Dot-and-dash fill, fine pen-like lines, bold outlines, acrylic on canvas/paper.",
        "listing_rules": [
            'Always mention: "Gond tribal art", "Madhya Pradesh", "dot-and-dash patterning".',
            'Never use: "realistic", "photographic", "western style".',
            'Claims: Only claim totemic or spiritual meaning if confirmed.',
        ],
        "sample_phrases": [
            '"intricate dot-and-dash patterning breathing life into every creature"',
            '"bold Gond outlines encasing mesmerizing repetitive textures"',
            '"vibrant Pardhan Gond interpretation of the natural world"',
            '"each scale, feather, and leaf built from thousands of tiny marks"',
            '"living folklore rendered in the ancient Gond pictorial tradition"',
        ],
    },
    "kerala_mural": {
        "full_name": "Kerala Mural (Temple mural painting of Kerala)",
        "origin": "Kerala, South India",
        "identity": (
            "You know it is a Kerala Mural because it features richly adorned "
            "deities and mythological figures with elaborate gold-toned "
            "ornamentation, defined by thick black outlines, flat bright "
            "colors (green, yellow, red), and highly stylized elongated eyes. "
            "Figures follow strict iconographic proportions (Tala system)."
        ),
        "techniques": "Natural pigments on lime-plastered walls, Panchavarna (5-color) palette, gold leaf highlights.",
        "listing_rules": [
            'Always mention: "Kerala mural tradition", "temple art", "Panchavarna palette".',
            'Never use: "tribal", "folk", "modern abstract", "perspective".',
            'Claims: Only claim specific deity identity if confirmed by artisan.',
        ],
        "sample_phrases": [
            '"resplendent deity adorned in traditional Kerala gold ornamentation"',
            '"Panchavarna palette — five sacred colors defining form and divinity"',
            '"elongated lotus eyes (Meen Kann) conveying divine compassion"',
            '"temple-wall grandeur translated onto canvas"',
            '"richly detailed crown (Kireedam) and celestial jewelry"',
        ],
    },
    "kangra": {
        "full_name": "Kangra (Pahari miniature painting of Himachal Pradesh)",
        "origin": "Kangra valley, Himachal Pradesh, India",
        "identity": (
            "You know it is Kangra because of its delicate lyrical style "
            "featuring softly modeled faces in three-quarter profile, lush "
            "green landscapes with undulating hills, and fine naturalistic "
            "detail. Dominated by themes of Radha-Krishna love (Sringara Rasa). "
            "Refined brushwork on wasli paper."
        ),
        "techniques": "Natural mineral pigments on hand-prepared wasli paper, fine squirrel-hair brushes, burnished surface.",
        "listing_rules": [
            'Always mention: "Kangra miniature", "Pahari school", "Himachal Pradesh".',
            'Never use: "tribal", "geometric", "abstract", "folk art".',
            'Claims: Only claim specific Gita Govinda or Nayika scenes if confirmed.',
        ],
        "sample_phrases": [
            '"lyrical Kangra naturalism capturing the tender Sringara Rasa"',
            '"lush Pahari hills rolling beneath monsoon-laden skies"',
            '"delicate three-quarter profile faces with almond-shaped eyes"',
            '"refined brushwork on hand-burnished wasli paper"',
            '"miniature mastery — each eyelash and jewel rendered with devotion"',
        ],
    },
    "kalighat": {
        "full_name": "Kalighat (Bazaar painting of Calcutta)",
        "origin": "Kalighat temple area, Kolkata, West Bengal, India",
        "identity": (
            "You know it is Kalighat because of its bold sweeping brush "
            "strokes that create volumetric forms with minimal lines. "
            "Figures are dramatically simplified with exaggerated features — "
            "large lotus eyes, prominent noses, rounded limbs. Silver/tin "
            "highlights on saris and ornaments. Flat bright washes."
        ),
        "techniques": "Broad sweeping brush on mill paper, silver tin foil highlights, flat color washes.",
        "listing_rules": [
            'Always mention: "Kalighat pat", "Kolkata", "19th-century bazaar art".',
            'Never use: "tribal", "folk", "miniature", "geometric".',
            'Claims: Only claim specific mythological narrative if confirmed.',
        ],
        "sample_phrases": [
            '"bold sweeping Kalighat brush capturing divine form in minimal strokes"',
            '"tin-foil shimmer on the goddess\'s sari — signature Kalighat luminance"',
            '"dramatic volumetric modeling with just three or four master strokes"',
            '"19th-century Calcutta bazaar energy preserved in paint"',
            '"lotus eyes and sensuously curved limbs — the Kalighat aesthetic"',
        ],
    },
    "pichwai": {
        "full_name": "Pichwai (Devotional art of Nathdwara)",
        "origin": "Nathdwara, Rajasthan, India",
        "identity": (
            "You know it is Pichwai because it depicts Shrinathji (child "
            "Krishna) as a central figure surrounded by dense lotus ponds, "
            "cows, gopris, peacocks, and seasonal festival decorations. "
            "Dark backgrounds with rich jewel-toned colors, gold highlights, "
            "and symmetrical compositions."
        ),
        "techniques": "Natural pigments and gold on cloth, starched cotton, meticulous layering, gold-leaf detailing.",
        "listing_rules": [
            'Always mention: "Pichwai", "Nathdwara", "Shrinathji", "Pushti Marg".',
            'Never use: "tribal", "folk", "abstract", "modern".',
            'Claims: Only claim specific festival (Annakut, Mangala, Sharad Purnima) if confirmed.',
        ],
        "sample_phrases": [
            '"sacred Pichwai depicting Shrinathji in his divine Swaroop"',
            '"dense lotus ponds radiating devotional abundance"',
            '"Nathdwara gold-leaf detailing illuminating the sacred narrative"',
            '"Pushti Marg devotional art — each brushstroke an act of seva"',
            '"jewel-toned festival decoration surrounding the beloved deity"',
        ],
    },
}


def load_data(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        data = json.load(f)
    valid = {k: v for k, v in data.items() if "error" not in v}
    return valid, len(data)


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
        if "subject_matter" in analysis:
            sub = analysis["subject_matter"].get("primary_subject")
            if sub:
                subjects[sub.lower().strip()] += 1

        if "motifs" in analysis:
            for k in ["flora", "fauna", "celestial", "geometric", "mythological"]:
                for m in flatten_list(analysis["motifs"].get(k, [])):
                    if len(m) > 2 and "none" not in m:
                        motifs[m] += 1

        if "technique" in analysis:
            tech = analysis["technique"].get("line_style")
            if tech:
                techniques[tech.lower().strip()] += 1

        if "color_palette" in analysis:
            dominant = flatten_list(analysis["color_palette"].get("dominant_colors", []))
            for c in dominant:
                if len(c) > 2:
                    colors[c.lower().strip()] += 1
            colors_str = " + ".join(sorted(dominant))
            if colors_str:
                color_combos[colors_str] += 1

        if "cultural_symbols" in analysis:
            for k in ["religious", "auspicious", "deity_attributes"]:
                for s in flatten_list(analysis["cultural_symbols"].get(k, [])):
                    if len(s) > 2 and "none" not in s:
                        symbols[s] += 1

    return {
        "total": total,
        "subjects": subjects.most_common(10),
        "motifs": motifs.most_common(),
        "colors": colors.most_common(),
        "color_combos": color_combos.most_common(5),
        "techniques": techniques.most_common(),
        "symbols": symbols.most_common(),
    }


def categorize_frequency(counter_list, total):
    universal, common, occasional = [], [], []
    for item, count in counter_list:
        pct = count / total
        if pct >= 0.8:
            universal.append(item)
        elif pct >= 0.5:
            common.append(item)
        elif pct >= 0.2:
            occasional.append(item)
    return universal, common, occasional


def generate_document(artform_key, patterns, total_images):
    info = ARTFORM_IDENTITY.get(artform_key, {})
    full_name = info.get("full_name", artform_key.title())
    origin = info.get("origin", "India")
    identity = info.get("identity", "")
    techniques_desc = info.get("techniques", "")
    listing_rules = info.get("listing_rules", [])
    sample_phrases = info.get("sample_phrases", [])

    u_motifs, c_motifs, o_motifs = categorize_frequency(patterns["motifs"], total_images)
    u_colors, c_colors, o_colors = categorize_frequency(patterns["colors"], total_images)
    u_sym, c_sym, o_sym = categorize_frequency(patterns["symbols"], total_images)

    universal_elements = u_motifs + u_colors + u_sym
    common_elements = c_motifs + c_colors + c_sym

    vocab = ""
    for item, _ in patterns["motifs"][:30]:
        vocab += f'- "{item}" \u2192 "{item.title()} \u2014 traditional {artform_key.title()} motif"\n'
    for item, _ in patterns["symbols"][:20]:
        vocab += f'- "{item}" \u2192 "{item.title()} \u2014 cultural/auspicious symbol"\n'

    rules_text = "\n".join([f"- {r}" for r in listing_rules])
    phrases_text = "\n".join([f"- {p}" for p in sample_phrases])

    # Add data-driven phrases from actual patterns
    for item, count in patterns["motifs"][:5]:
        phrases_text += f'\n- "authentic {artform_key.title()} {item} motif rendered with traditional precision"'
    for item, count in patterns["subjects"][:3]:
        phrases_text += f'\n- "traditional {artform_key.title()} depiction of {item}"'

    doc = f"""---
ARTFORM: {full_name}
ORIGIN: {origin}
DATASET: {total_images} images analyzed
DATE: {datetime.now().strftime("%Y-%m-%d")}

SECTION 1: DEFINING VISUAL IDENTITY
{identity}

SECTION 2: UNIVERSAL ELEMENTS
{artform_key.title()} ALWAYS has:
{chr(10).join(['- ' + e for e in universal_elements]) if universal_elements else '- See common elements below'}

SECTION 3: COMMON ELEMENTS
{artform_key.title()} USUALLY has:
{chr(10).join(['- ' + e for e in common_elements]) if common_elements else '- Various regional motifs'}

SECTION 4: TECHNIQUE GUIDE
Primary technique: {techniques_desc}
Observed line styles:
{chr(10).join(['- ' + t[0] + ': ' + str(round(t[1]/total_images*100, 1)) + '%' for t in patterns['techniques'][:5]])}

SECTION 5: COLOR VOCABULARY
Most common colors:
{chr(10).join(['- ' + e[0] for e in patterns['colors'][:10]])}
Top color combinations:
{chr(10).join(['- ' + e[0] for e in patterns['color_combos']])}

SECTION 6: MOTIF DICTIONARY
{vocab}

SECTION 7: SUBJECT MATTER GUIDE
Top Subjects:
{chr(10).join(['- ' + str(e[0]) + ' (' + str(round(e[1]/total_images*100, 1)) + '%)' for e in patterns['subjects']])}

SECTION 8: QUALITY ASSESSMENT RUBRIC
High quality {artform_key.title()} shows:
- Precise, confident line work
- Balanced composition and spacing
- Authentic color palette
- Rich motif vocabulary
Low quality shows:
- Inconsistent or shaky lines
- Poor spacing or unbalanced layout
- Non-traditional color choices

SECTION 9: LISTING GENERATION RULES
{rules_text}

SECTION 10: SAMPLE LISTING PHRASES
{phrases_text}
---"""
    return doc


def chunk_document(doc):
    lines = doc.split("\n")
    chunks = ["", "", "", "", ""]
    current_chunk = 0

    for line in lines:
        if "SECTION 3:" in line:
            current_chunk = 1
        elif "SECTION 5:" in line:
            current_chunk = 2
        elif "SECTION 7:" in line:
            current_chunk = 3
        elif "SECTION 9:" in line:
            current_chunk = 4
        chunks[current_chunk] += line + "\n"

    return chunks


def save_to_chroma(artform_key, chunks, image_count):
    store = get_vector_store()

    sections = [
        "Sections 1-2 (Identity + Universal)",
        "Section 3-4 (Common + Technique)",
        "Section 5-6 (Color + Motif Dictionary)",
        "Section 7-8 (Subject + Quality)",
        "Section 9-10 (Listing Rules + Phrases)",
    ]

    documents = []
    for i, chunk in enumerate(chunks):
        documents.append({
            "id": f"{artform_key}_knowledge_v1_chunk{i+1}",
            "text": chunk,
            "metadata": {
                "artform": artform_key,
                "source": "visual_dataset_analysis",
                "dataset_size": image_count,
                "type": "visual_knowledge",
                "section": sections[i],
                "authority": "tier_2_visual",
            },
        })

    store.add_documents(documents)
    return store


def verify_retrieval(store, artform_key):
    print(f"\n--- CHROMA DB VERIFICATION ({artform_key}) ---")
    res = store.query(f"{artform_key} painting techniques motifs", k=3)
    print(f"Query: '{artform_key} painting techniques motifs'")
    for i, r in enumerate(res):
        print(f"  Result {i+1} [score {r['similarity']:.2f}]: {r['metadata'].get('section', '')}")
    return len(res)


def main():
    if len(sys.argv) < 2:
        print("Usage: python scripts/compile_artform.py ARTFORM_KEY")
        sys.exit(1)

    artform_key = sys.argv[1].lower()
    results_file = f"{artform_key}_analysis_results.json"

    if not Path(results_file).exists():
        print(f"ERROR: {results_file} not found. Run analyze_artform.py first.")
        sys.exit(1)

    data, total_files = load_data(results_file)
    print(f"Loaded {len(data)} successfully analyzed images out of {total_files}")

    patterns = analyze_patterns(data)
    doc = generate_document(artform_key, patterns, len(data))

    doc_file = f"{artform_key}_knowledge_document.txt"
    with open(doc_file, "w", encoding="utf-8") as f:
        f.write(doc)
    print(f"Knowledge document saved to {doc_file}")

    chunks = chunk_document(doc)
    store = save_to_chroma(artform_key, chunks, len(data))
    retrieved = verify_retrieval(store, artform_key)

    # Summary
    top3 = [p[0] for p in patterns["motifs"][:3]]
    defining = ARTFORM_IDENTITY.get(artform_key, {}).get("identity", "")[:80]

    print(f"\n{'='*50}")
    print(f"ARTFORM: {artform_key.upper()}")
    print(f"IMAGES ANALYZED: {len(data)}/{total_files}")
    print(f"CHUNKS SAVED: 5")
    print(f"TOP 3 PATTERNS: {', '.join(top3)}")
    print(f"DEFINING CHARACTERISTIC: {defining}...")
    print(f"RETRIEVAL VERIFIED: {retrieved} chunks found")
    print(f"STATUS: DONE \u2705")
    print(f"{'='*50}")


if __name__ == "__main__":
    main()
