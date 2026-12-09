# AI PDF Mock Test Generator (Mobile)

## क्या चाहिए
- Python 3.10+
- OpenAI API key और API billing enabled
- इंटरनेट

## लोकल कंप्यूटर पर चलाना
1. ZIP extract करें।
2. टर्मिनल/कमांड प्रॉम्प्ट में इस folder में जाएं।
3. Dependencies install करें:
   `pip install -r requirements.txt`
4. API key environment variable में सेट करें:
   - Windows PowerShell: `$env:OPENAI_API_KEY="आपकी_API_KEY"`
   - macOS/Linux: `export OPENAI_API_KEY="आपकी_API_KEY"`
5. चलाएं: `uvicorn app:app --host 0.0.0.0 --port 8000`
6. ब्राउज़र में `http://127.0.0.1:8000` खोलें।

## मोबाइल पर
फोन पर अकेली HTML फाइल खोलने से AI बैकएंड नहीं चलेगा। ऐप को किसी Python hosting service पर deploy करें, फिर मिले HTTPS URL को मोबाइल Chrome में खोलें। Hosting dashboard में `OPENAI_API_KEY` नाम का secret/environment variable सेट करें। फोन और कंप्यूटर एक ही Wi-Fi पर हों तो कंप्यूटर का local IP और port 8000 भी इस्तेमाल किया जा सकता है, लेकिन firewall अनुमति जरूरी है।

## Render जैसे Python hosting पर
- Build command: `pip install -r requirements.txt`
- Start command: `uvicorn app:app --host 0.0.0.0 --port $PORT`
- Environment variable: `OPENAI_API_KEY` = आपकी API key
- वैकल्पिक: `OPENAI_MODEL` = उपलब्ध मॉडल ID (डिफ़ॉल्ट `gpt-6.2-astra`)

## विश्वसनीयता और गोपनीयता
- PDF को API में भेजा जाता है; यह पूरी तरह offline या केवल-device processing नहीं है।
- सर्वर API key को ब्राउज़र में नहीं भेजता।
- AI पहले MCQ बनाता है, फिर दूसरे स्वतंत्र चरण में उसी PDF के विरुद्ध उत्तर जांचता है। जिन प्रश्नों का स्पष्ट प्रमाण नहीं मिलता, उन्हें हटाया जाता है।
- AI सत्यापन से गलती का जोखिम घटता है, लेकिन शून्य नहीं होता। PDF पृष्ठ/उद्धरण को मूल सामग्री से जांचें।
- सर्वर अस्थायी PDF फाइल हटाता है और API पर अपलोड की गई फाइल को request के अंत में delete करने की कोशिश करता है।
- यह starter app सार्वजनिक इंटरनेट पर बिना अतिरिक्त सुरक्षा/दर-सीमा के बड़े पैमाने पर deploy करने के लिए तैयार नहीं है। निजी उपयोग के लिए रखें; सार्वजनिक deployment में authentication, rate limiting और usage limits जोड़ें।
