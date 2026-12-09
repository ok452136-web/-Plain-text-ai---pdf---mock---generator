import os, json, tempfile
from typing import Any
from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from openai import OpenAI

app = FastAPI(title="AI PDF Mock Test Generator")
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
MODEL = os.environ.get("OPENAI_MODEL", "gpt-6.2-astra")
MAX_BYTES = 45 * 1024 * 1024

QUESTION_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "topic_summary": {"type": "string"},
        "questions": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "question": {"type": "string"},
                    "options": {"type": "array", "items": {"type": "string"}},
                    "correct_index": {"type": "integer"},
                    "explanation": {"type": "string"},
                    "source_page": {"type": "string"},
                    "evidence_quote": {"type": "string"}
                },
                "required": ["question", "options", "correct_index", "explanation", "source_page", "evidence_quote"]
            }
        }
    },
    "required": ["topic_summary", "questions"]
}

VERIFY_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "checks": {
            "type": "array",
            "items": {
                "type": "object",
                "additionalProperties": False,
                "properties": {
                    "index": {"type": "integer"},
                    "supported": {"type": "boolean"},
                    "correct_index": {"type": "integer"},
                    "reason": {"type": "string"},
                    "source_page": {"type": "string"},
                    "evidence_quote": {"type": "string"}
                },
                "required": ["index", "supported", "correct_index", "reason", "source_page", "evidence_quote"]
            }
        }
    },
    "required": ["checks"]
}

def call_json(file_id: str, prompt: str, schema: dict, schema_name: str) -> dict:
    response = client.responses.create(
        model=MODEL,
        input=[{
            "role": "user",
            "content": [
                {"type": "input_file", "file_id": file_id, "detail": "high"},
                {"type": "input_text", "text": prompt}
            ]
        }],
        text={"format": {
            "type": "json_schema",
            "name": schema_name,
            "strict": True,
            "schema": schema
        }}
    )
    try:
        return json.loads(response.output_text)
    except Exception as exc:
        raise RuntimeError("AI से मान्य structured output नहीं मिला। दोबारा प्रयास करें।") from exc

@app.get("/", response_class=HTMLResponse)
def home():
    with open("static/index.html", "r", encoding="utf-8") as f:
        return f.read()

@app.post("/api/generate")
async def generate(
    pdf: UploadFile = File(...),
    count: int = Form(25),
    exam: str = Form("RRB NTPC"),
    difficulty: str = Form("मिश्रित"),
    language: str = Form("Hindi"),
    negative: str = Form("1/3")
):
    if not os.environ.get("OPENAI_API_KEY"):
        raise HTTPException(500, "सर्वर पर OPENAI_API_KEY सेट नहीं है।")
    if pdf.content_type != "application/pdf" and not (pdf.filename or "").lower().endswith(".pdf"):
        raise HTTPException(400, "कृपया PDF फाइल ही अपलोड करें।")
    if count not in (25, 50, 100):
        raise HTTPException(400, "प्रश्न संख्या 25, 50 या 100 होनी चाहिए।")
    data = await pdf.read()
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "PDF 45 MB से छोटी रखें।")
    if len(data) < 100:
        raise HTTPException(400, "PDF खाली या पढ़ने योग्य नहीं है।")

    temp_path = None
    uploaded = None
    try:
        with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
            tmp.write(data)
            temp_path = tmp.name
        with open(temp_path, "rb") as stream:
            uploaded = client.files.create(file=stream, purpose="user_data")

        generation_prompt = f"""
आप रेलवे प्रतियोगी परीक्षा के अनुभवी प्रश्न-निर्माता हैं। संलग्न PDF को पढ़कर {count} उच्च-गुणवत्ता वाले MCQ बनाएं।
परीक्षा स्तर: {exam}. कठिनाई: {difficulty}. भाषा: {language}.
नियम:
1. केवल PDF में स्पष्ट रूप से समर्थित तथ्यों/अवधारणाओं से प्रश्न बनाएं। बाहरी ज्ञान न जोड़ें।
2. हर प्रश्न के ठीक 4 अलग-अलग विकल्प हों। एक ही निर्विवाद सही उत्तर हो।
3. correct_index 0-based हो (A=0, B=1, C=2, D=3)।
4. प्रश्न परीक्षा-शैली के हों; केवल वाक्य से शब्द हटाकर रिक्त स्थान वाले प्रश्न न बनाएं।
5. प्रश्नों में विविधता रखें: तथ्य, अवधारणा, कारण, तुलना, कालक्रम/मिलान जहाँ PDF समर्थन करे।
6. प्रत्येक उत्तर के लिए PDF का सटीक छोटा evidence_quote दें और source_page में PDF का पृष्ठ क्रमांक लिखें। अनुमान से पेज नंबर न बनाएं; पता न हो तो "पृष्ठ स्पष्ट नहीं" लिखें।
7. यदि PDF से पर्याप्त तथ्य नहीं मिलते तो कम प्रश्न दें; संख्या पूरी करने के लिए प्रश्न/उत्तर न गढ़ें।
8. explanation हिंदी में स्पष्ट हो और बताए कि सही विकल्प क्यों सही है।
9. अस्पष्ट, विरोधाभासी या अपूर्ण जानकारी पर प्रश्न न बनाएं।
topic_summary में PDF के मुख्य टॉपिक का संक्षिप्त सार दें।
"""
        generated = call_json(uploaded.id, generation_prompt, QUESTION_SCHEMA, "railway_mcq_set")
        candidates = generated.get("questions", [])[:count]
        if not candidates:
            raise HTTPException(422, "PDF से पर्याप्त स्पष्ट सामग्री नहीं मिली। टेक्स्ट वाली/अधिक स्पष्ट PDF आज़माएं।")

        verification_prompt = (
            "आप स्वतंत्र तथ्य-जाँचकर्ता हैं। उसी PDF को स्रोत मानकर नीचे दिए हर MCQ को एक-एक करके जांचें। "
            "JSON डेटा में हर प्रश्न का index ज्यों का त्यों लौटाएं। supported=true केवल तभी जब प्रश्न का तथ्य "
            "और प्रस्तावित सही उत्तर PDF के स्पष्ट पाठ/चित्र से प्रमाणित हों। यदि उत्तर गलत है तो PDF से प्रमाणित "
            "सही correct_index दें। यदि प्रमाण नहीं मिलता, प्रश्न अस्पष्ट है, एक से अधिक उत्तर संभव हैं, या quote "
            "समर्थन नहीं करता तो supported=false करें। कोई बाहरी ज्ञान इस्तेमाल न करें। source_page और evidence_quote "
            "PDF से ही दें; अनुमान न लगाएं।\nMCQ DATA:\n" + json.dumps(candidates, ensure_ascii=False)
        )
        verified = call_json(uploaded.id, verification_prompt, VERIFY_SCHEMA, "verified_mcqs")
        checks = {int(c["index"]): c for c in verified.get("checks", []) if isinstance(c.get("index"), int)}
        accepted = []
        rejected = 0
        for i, q in enumerate(candidates):
            check = checks.get(i)
            if not check or not check.get("supported"):
                rejected += 1
                continue
            ci = check.get("correct_index", q.get("correct_index", -1))
            if not isinstance(ci, int) or ci < 0 or ci > 3 or len(q.get("options", [])) != 4:
                rejected += 1
                continue
            # Use verifier's corrected answer and evidence. Preserve the explanation but append the verification note.
            q["correct_index"] = ci
            q["source_page"] = check.get("source_page") or q.get("source_page", "")
            q["evidence_quote"] = check.get("evidence_quote") or q.get("evidence_quote", "")
            q["explanation"] = (q.get("explanation", "") + " " + check.get("reason", "")).strip()
            q["id"] = len(accepted)
            accepted.append(q)

        if not accepted:
            raise HTTPException(422, "AI जाँच में कोई प्रश्न PDF से पर्याप्त रूप से सत्यापित नहीं हुआ। अधिक स्पष्ट या विस्तृत PDF दें।")
        return {
            "topic_summary": generated.get("topic_summary", ""),
            "questions": accepted,
            "requested": count,
            "verified_count": len(accepted),
            "rejected_count": rejected,
            "exam": exam,
            "negative": negative,
            "notice": "AI की स्वतंत्र जाँच में केवल समर्थित प्रश्न रखे गए हैं। फिर भी परीक्षा से पहले मूल PDF से मिलान करें।"
        }
    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(502, f"AI सेवा में समस्या: {str(exc)[:350]}") from exc
    finally:
        if uploaded:
            try:
                client.files.delete(uploaded.id)
            except Exception:
                pass
        if temp_path and os.path.exists(temp_path):
            os.remove(temp_path)

app.mount("/static", StaticFiles(directory="static"), name="static")
