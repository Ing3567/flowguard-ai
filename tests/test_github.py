import os
from litellm import completion

# เอาคีย์อันใหม่ล่าสุด (github_pat_...) มาวางในเครื่องหมายคำพูดนี้ตรงๆ เลย!
import os
api_key = os.environ.get("GITHUB_API_KEY")

print("🔄 กำลังทดสอบยิง API ไปหา GitHub Models...")

try:
    response = completion(
        model="github/gpt-4o-mini",
        messages=[{"role": "user", "content": "วันนี้อกกาศเป็นยังไงบ้าง?"}],
        drop_params=True 
    )
    print("\n✅ สำเร็จโว้ยยย! AI ตอบกลับมาว่า:")
    print("🤖", response.choices[0].message.content)

except Exception as e:
    print("\n❌ พัง! Error ที่เจอคือ:")
    print(e)