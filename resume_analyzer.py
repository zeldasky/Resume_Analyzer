"""
PDF 이력서 AI 분석 프로그램 - TXT 출력 버전
OCR → AI 분석 → TXT 파일 저장
"""

import os
import re
import json
from pathlib import Path
from datetime import datetime
import pytesseract
from PIL import Image, ImageEnhance
from pdf2image import convert_from_path


class ResumeAnalyzer:
    def __init__(self, mode="ollama", api_key=None, poppler_path=None, tesseract_path=None):
        """초기화"""
        self.mode = mode
        self.api_key = api_key
        self.poppler_path = poppler_path

        # Tesseract 설정
        if tesseract_path and os.path.exists(tesseract_path):
            pytesseract.pytesseract.tesseract_cmd = tesseract_path
            print(f"✅ Tesseract: {tesseract_path}")
        else:
            default_paths = [
                r"C:\Program Files\Tesseract-OCR\tesseract.exe",
                r"C:\Program Files (x86)\Tesseract-OCR\tesseract.exe",
            ]
            for path in default_paths:
                if os.path.exists(path):
                    pytesseract.pytesseract.tesseract_cmd = path
                    print(f"✅ Tesseract 자동 감지: {path}")
                    break

        # Tesseract 확인
        try:
            version = pytesseract.get_tesseract_version()
            print(f"✅ Tesseract 버전: {version}")
            langs = pytesseract.get_languages()
            if 'kor' in langs:
                print(f"✅ 한국어 지원")
            else:
                print(f"⚠️  한국어 미지원")
        except Exception as e:
            print(f"⚠️  Tesseract 확인 실패: {e}")

        # AI 모드 설정
        self._setup_ai_mode()

    def _setup_ai_mode(self):
        """AI 모드 설정"""
        if self.mode == "ollama":
            try:
                import requests
                response = requests.get("http://localhost:11434/api/tags", timeout=2)
                if response.status_code == 200:
                    models = response.json().get('models', [])
                    if models:
                        model_names = [m['name'] for m in models]
                        print(f"✅ Ollama 연결 성공")
                        print(f"   모델: {', '.join(model_names)}")

                        # 모델 선택
                        if 'llama3.2:latest' in model_names:
                            self.ollama_model = 'llama3.2:latest'
                        elif 'llama3.1:latest' in model_names:
                            self.ollama_model = 'llama3.1:latest'
                        else:
                            self.ollama_model = model_names[0]

                        print(f"   사용: {self.ollama_model}")
                    else:
                        print("⚠️  Ollama 모델 없음")
                        self.mode = "simple"
                else:
                    self.mode = "simple"
            except Exception as e:
                print(f"⚠️  Ollama 연결 실패: {e}")
                self.mode = "simple"

        elif self.mode in ["openai", "claude", "gemini"]:
            if not self.api_key:
                print(f"⚠️  {self.mode.upper()} API 키 필요")
                self.mode = "simple"
            else:
                print(f"✅ {self.mode.upper()} 모드")

    def extract_text_from_pdf(self, pdf_path):
        """PDF → OCR"""
        try:
            print(f"  📄 PDF 변환 중...")

            # Poppler로 이미지 변환
            images = None

            if self.poppler_path and os.path.exists(self.poppler_path):
                try:
                    images = convert_from_path(pdf_path, poppler_path=self.poppler_path, dpi=300)
                except:
                    pass

            if images is None:
                try:
                    images = convert_from_path(pdf_path, dpi=300)
                except:
                    pass

            if images is None:
                common_paths = [r"C:\poppler\Library\bin", r"C:\poppler\bin"]
                for path in common_paths:
                    if os.path.exists(path):
                        try:
                            images = convert_from_path(pdf_path, poppler_path=path, dpi=300)
                            self.poppler_path = path
                            break
                        except:
                            continue

            if images is None:
                raise Exception("Poppler 없음")

            print(f"  🖼️  {len(images)}페이지")

            # OCR
            text = ""
            for i, image in enumerate(images, 1):
                print(f"  🔍 페이지 {i}/{len(images)} OCR...")

                try:
                    image = image.convert('L')
                    enhancer = ImageEnhance.Contrast(image)
                    image = enhancer.enhance(2.5)
                    enhancer = ImageEnhance.Sharpness(image)
                    image = enhancer.enhance(2.0)
                except:
                    pass

                try:
                    page_text = pytesseract.image_to_string(image, lang='kor+eng', config='--psm 6 --oem 3')
                    text += page_text + "\n"
                except:
                    try:
                        page_text = pytesseract.image_to_string(image, lang='eng')
                        text += page_text + "\n"
                    except:
                        pass

            korean_chars = len([c for c in text if '가' <= c <= '힣'])
            print(f"  ✅ OCR 완료 - {len(text)}자 (한글 {korean_chars}자)")

            return text.strip()

        except Exception as e:
            print(f"❌ PDF 처리 실패: {e}")
            return None

    def analyze_with_ai(self, ocr_text, filename):
        """AI 분석"""
        if self.mode == "ollama":
            return self._analyze_with_ollama(ocr_text, filename)
        elif self.mode == "openai":
            return self._analyze_with_openai(ocr_text, filename)
        elif self.mode == "claude":
            return self._analyze_with_claude(ocr_text, filename)
        elif self.mode == "gemini":
            return self._analyze_with_gemini(ocr_text, filename)
        else:
            return self._simple_extract(ocr_text, filename)

    def _analyze_with_ollama(self, text, filename):
        """Ollama 분석"""
        try:
            import requests

            prompt = f"""다음은 OCR로 추출한 한국어 이력서입니다. 
아래 형식으로 정확하게 정보를 추출하여 정리된 텍스트로 반환하세요.

이력서 OCR 텍스트:
{text[:8000]}

다음 형식으로 정리하세요:

=================================================================
이력서 분석 결과
=================================================================

[기본 정보]
성명: 홍길동
생년월일: 1990년 1월 1일
주소: 서울시 강남구 테헤란로 123
연락처: 010-1234-5678
이메일: hong@example.com

[학력 사항]
- 서울대학교 컴퓨터공학과 학사 졸업 (2010.03 ~ 2014.02)
- 서울대학교 대학원 석사 졸업 (2014.03 ~ 2016.02)

[경력 사항]
총 경력: 5년 3개월

1. 삼성전자 (2020.01 ~ 2023.12, 4년)
   - 직책/직급: 선임연구원
   - 소속: 반도체 개발팀
   - 주요업무: 
     * 반도체 설계 및 개발
     * AI 칩 아키텍처 설계
     * 팀 프로젝트 리딩

2. 네이버 (2018.03 ~ 2019.12, 1년 9개월)
   - 직책/직급: 주임연구원
   - 소속: AI Lab
   - 주요업무:
     * 머신러닝 모델 개발
     * 추천 시스템 구축

[핵심 역량]
- 프로그래밍: Python, Java, C++, CUDA
- AI/ML: TensorFlow, PyTorch, 딥러닝
- 기타: Git, Docker, Linux

[자격증]
- 정보처리기사 (2014)
- AWS Certified Solutions Architect (2020)

[외국어]
- 영어: 능통 (TOEIC 950)
- 일본어: 중급 (JLPT N2)

[수상 경력]
- 삼성전자 우수사원상 (2022)
- 대학 졸업 우등상 (2014)

=================================================================

위 형식으로 정확하게 정리하세요. 정보가 없으면 해당 항목은 생략하세요."""

            print("  🤖 Ollama AI 분석 중...")

            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": self.ollama_model,
                    "prompt": prompt,
                    "stream": False,
                    "options": {"temperature": 0.1, "num_predict": 4000}
                },
                timeout=180
            )

            if response.status_code == 200:
                result = response.json()
                ai_result = result.get("response", "").strip()

                if ai_result and len(ai_result) > 100:
                    print(f"  ✅ AI 분석 성공")
                    return {
                        'filename': filename,
                        'ai_result': ai_result,
                        'ocr_text': text,
                        'method': 'Ollama AI'
                    }

            print(f"  🔄 간단 추출로 전환")
            return self._simple_extract(text, filename)

        except Exception as e:
            print(f"  ⚠️  Ollama 실패: {e}")
            return self._simple_extract(text, filename)

    def _analyze_with_openai(self, text, filename):
        """OpenAI 분석"""
        try:
            from openai import OpenAI
            client = OpenAI(api_key=self.api_key)

            prompt = f"""다음은 OCR로 추출한 한국어 이력서입니다. 정보를 추출하여 보기 좋게 정리하세요.

{text[:6000]}

형식:
=================================================================
이력서 분석 결과
=================================================================

[기본 정보]
성명: 
생년월일: 
주소: 
연락처: 
이메일: 

[학력 사항]
...

[경력 사항]
총 경력: 
...

[핵심 역량]
...

위 형식으로 정리하세요."""

            print("  🤖 OpenAI GPT 분석 중...")

            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": "이력서 분석 전문가"},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1,
                max_tokens=3000
            )

            ai_result = response.choices[0].message.content.strip()
            print(f"  ✅ GPT 분석 성공")

            return {
                'filename': filename,
                'ai_result': ai_result,
                'ocr_text': text,
                'method': 'OpenAI GPT'
            }

        except Exception as e:
            print(f"  ⚠️  OpenAI 실패: {e}")
            return self._simple_extract(text, filename)

    def _analyze_with_claude(self, text, filename):
        """Claude 분석"""
        try:
            import anthropic
            client = anthropic.Anthropic(api_key=self.api_key)

            prompt = f"""다음은 OCR로 추출한 한국어 이력서입니다. 정보를 추출하여 보기 좋게 정리하세요.

{text[:6000]}

형식에 맞춰 정리하세요."""

            print("  🤖 Claude AI 분석 중...")

            message = client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=3000,
                temperature=0.1,
                messages=[{"role": "user", "content": prompt}]
            )

            ai_result = message.content[0].text.strip()
            print(f"  ✅ Claude 분석 성공")

            return {
                'filename': filename,
                'ai_result': ai_result,
                'ocr_text': text,
                'method': 'Claude AI'
            }

        except Exception as e:
            print(f"  ⚠️  Claude 실패: {e}")
            return self._simple_extract(text, filename)

    def _analyze_with_gemini(self, text, filename):
        """Gemini 분석"""
        try:
            import google.generativeai as genai
            genai.configure(api_key=self.api_key)
            model = genai.GenerativeModel('gemini-1.5-flash')

            prompt = f"""다음은 OCR로 추출한 한국어 이력서입니다. 정보를 추출하여 보기 좋게 정리하세요.

{text[:6000]}"""

            print("  🤖 Gemini AI 분석 중...")

            response = model.generate_content(prompt)
            ai_result = response.text.strip()
            print(f"  ✅ Gemini 분석 성공")

            return {
                'filename': filename,
                'ai_result': ai_result,
                'ocr_text': text,
                'method': 'Gemini AI'
            }

        except Exception as e:
            print(f"  ⚠️  Gemini 실패: {e}")
            return self._simple_extract(text, filename)

    def _simple_extract(self, text, filename):
        """간단 추출"""
        print("  📝 간단 추출 모드")

        result = f"""=================================================================
이력서 분석 결과 (간단 추출)
=================================================================

[기본 정보]
성명: {self._find_name(text)}
생년월일: {self._find_birth(text)}
주소: {self._find_address(text)}
연락처: {self._find_phone(text)}
이메일: {self._find_email(text)}

[학력 사항]
{self._find_education(text)}

[경력 사항]
총 경력: {self._find_total_career(text)}

=================================================================
"""

        return {
            'filename': filename,
            'ai_result': result,
            'ocr_text': text,
            'method': '간단 추출'
        }

    def _find_name(self, text):
        patterns = [r'성\s*명\s*[:\s]\s*([가-힣]{2,4})', r'이\s*름\s*[:\s]\s*([가-힣]{2,4})']
        for pattern in patterns:
            match = re.search(pattern, text)
            if match:
                return match.group(1).strip()
        return ""

    def _find_birth(self, text):
        pattern = r'(\d{4})\s*년\s*(\d{1,2})\s*월'
        match = re.search(pattern, text)
        return f"{match.group(1)}년 {match.group(2)}월" if match else ""

    def _find_address(self, text):
        pattern = r'(서울|부산|대구|인천|광주|대전|울산|세종|경기)[^\n]{10,50}'
        match = re.search(pattern, text)
        return match.group(0).strip() if match else ""

    def _find_phone(self, text):
        pattern = r'(010[-\s]?\d{4}[-\s]?\d{4})'
        match = re.search(pattern, text)
        return match.group(1) if match else ""

    def _find_email(self, text):
        pattern = r'([a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,})'
        match = re.search(pattern, text)
        return match.group(1) if match else ""

    def _find_education(self, text):
        lines = text.split('\n')
        for line in lines:
            if '대학' in line and '고등학교' not in line:
                cleaned = re.sub(r'\d{4}[./]\d{2}', '', line).strip()
                if len(cleaned) >= 5:
                    return cleaned[:100]
        return ""

    def _find_total_career(self, text):
        pattern = r'(\d+)\s*년\s*(\d+)\s*개월'
        match = re.search(pattern, text)
        return f"{match.group(1)}년 {match.group(2)}개월" if match else ""

    def process_folder(self, folder_path):
        """폴더 처리"""
        folder = Path(folder_path)
        if not folder.exists():
            print(f"❌ 폴더 없음: {folder_path}")
            return []

        pdf_files = list(folder.glob("*.pdf"))
        if not pdf_files:
            print(f"⚠️  PDF 없음")
            return []

        print(f"\n📁 {len(pdf_files)}개 PDF 발견")
        print(f"🔧 분석 모드: {self.mode.upper()}\n")

        results = []
        for i, pdf_file in enumerate(pdf_files, 1):
            print(f"\n{'='*60}")
            print(f"[{i}/{len(pdf_files)}] {pdf_file.name}")
            print(f"{'='*60}")

            ocr_text = self.extract_text_from_pdf(pdf_file)
            if not ocr_text:
                print(f"  ⚠️  OCR 실패")
                continue

            data = self.analyze_with_ai(ocr_text, pdf_file.name)
            results.append(data)

            print(f"  ✅ 완료 - {data['method']}")

        return results

    def save_txt_reports(self, results, output_folder):
        """TXT 파일로 저장"""
        if not results:
            print("❌ 저장할 데이터 없음")
            return

        output_path = Path(output_folder)
        output_path.mkdir(parents=True, exist_ok=True)

        # 1. 개별 TXT 파일 저장
        analysis_folder = output_path / "AI_분석결과"
        analysis_folder.mkdir(exist_ok=True)

        for data in results:
            filename = data['filename'].replace('.pdf', '_분석결과.txt')
            txt_path = analysis_folder / filename

            with open(txt_path, 'w', encoding='utf-8') as f:
                f.write(f"파일명: {data['filename']}\n")
                f.write(f"분석방법: {data['method']}\n")
                f.write(f"분석일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("\n")
                f.write(data['ai_result'])

        print(f"✅ 개별 분석 결과 저장: {analysis_folder}")
        print(f"   파일 수: {len(results)}개")

        # 2. 통합 TXT 파일 저장
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        summary_path = output_path / f"전체_이력서_분석_{timestamp}.txt"

        with open(summary_path, 'w', encoding='utf-8') as f:
            f.write("="*70 + "\n")
            f.write("이력서 AI 분석 통합 보고서\n")
            f.write("="*70 + "\n")
            f.write(f"생성일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"분석모드: {self.mode.upper()}\n")
            f.write(f"총 이력서 수: {len(results)}개\n")
            f.write("="*70 + "\n\n")

            for i, data in enumerate(results, 1):
                f.write(f"\n\n{'='*70}\n")
                f.write(f"[{i}/{len(results)}] {data['filename']}\n")
                f.write(f"{'='*70}\n\n")
                f.write(data['ai_result'])
                f.write("\n\n")

        print(f"✅ 통합 보고서 저장: {summary_path}")

        # 3. OCR 원본 텍스트 저장
        ocr_folder = output_path / "OCR_원본텍스트"
        ocr_folder.mkdir(exist_ok=True)

        for data in results:
            filename = data['filename'].replace('.pdf', '_OCR원본.txt')
            ocr_path = ocr_folder / filename

            with open(ocr_path, 'w', encoding='utf-8') as f:
                f.write(f"파일명: {data['filename']}\n")
                f.write(f"추출일시: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write(f"텍스트 길이: {len(data['ocr_text'])}자\n")
                f.write("="*70 + "\n\n")
                f.write(data['ocr_text'])

        print(f"✅ OCR 원본 저장: {ocr_folder}")

        # 4. JSON 백업 저장
        json_path = output_path / f"분석결과_백업_{timestamp}.json"
        json_data = {
            "생성일시": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "분석모드": self.mode.upper(),
            "총_이력서_수": len(results),
            "결과": results
        }

        with open(json_path, 'w', encoding='utf-8') as f:
            json.dump(json_data, f, ensure_ascii=False, indent=2)

        print(f"✅ JSON 백업 저장: {json_path}")


def main():
    """메인 함수"""
    print("="*70)
    print("  PDF 이력서 AI 분석 프로그램 (TXT 출력)")
    print("="*70)

    # AI 모드 선택
    print("\n🤖 AI 분석 모드:")
    print("  1. Ollama (무료, 로컬, 추천)")
    print("  2. OpenAI GPT (유료)")
    print("  3. Claude (유료)")
    print("  4. Gemini (무료/유료)")

    mode_choice = input("\n선택 (1/2/3/4) [기본: 1]: ").strip() or "1"
    mode_map = {"1": "ollama", "2": "openai", "3": "claude", "4": "gemini"}
    mode = mode_map.get(mode_choice, "ollama")

    # API 키
    api_key = None
    if mode in ["openai", "claude", "gemini"]:
        api_key = input(f"\n🔑 {mode.upper()} API 키: ").strip()
        if not api_key:
            print("⚠️  API 키 없음 - Ollama로 전환")
            mode = "ollama"

    # 경로
    poppler_path = input("\n📂 Poppler 경로 (Enter=자동): ").strip() or None
    tesseract_path = input("📂 Tesseract 경로 (Enter=자동): ").strip() or None
    folder_path = input("📂 PDF 폴더 경로: ").strip()

    # 분석
    analyzer = ResumeAnalyzer(
        mode=mode,
        api_key=api_key,
        poppler_path=poppler_path,
        tesseract_path=tesseract_path
    )

    results = analyzer.process_folder(folder_path)

    if results:
        analyzer.save_txt_reports(results, folder_path)

        print(f"\n{'='*70}")
        print(f"  ✅ 총 {len(results)}명 처리 완료")
        print(f"  📁 저장 위치: {folder_path}")
        print(f"     - AI_분석결과/ (개별 TXT)")
        print(f"     - 전체_이력서_분석_*.txt (통합)")
        print(f"     - OCR_원본텍스트/ (OCR 원본)")
        print(f"     - 분석결과_백업_*.json (JSON)")
        print(f"{'='*70}\n")
    else:
        print("\n❌ 처리된 이력서 없음")


if __name__ == "__main__":
    main()
