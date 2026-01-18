# 티바인 블로그 자동화 시스템 🚀

네이버 블로그 글과 AI 이미지를 자동 생성하는 Python 도구입니다.

## 기능

- 📥 참고 블로그 URL 크롤링
- ✍️ GPT-4o 기반 블로그 글 생성 (두괄식, 네이버 SEO 최적화)
- 🎨 DALL-E 3 이미지 자동 생성
- 🚫 AI 글투 회피

## 설치

```bash
# 가상환경 생성 및 활성화
python3 -m venv venv
source venv/bin/activate

# 의존성 설치
pip install -r requirements.txt

# 환경변수 설정
cp .env.example .env
# .env 파일에 OpenAI API 키 입력
```

## 사용법

```bash
# 레퍼런스 없이 생성
python main.py generate --no-ref -k "저당 유자차"

# 참고 블로그 URL 사용
python main.py generate "https://blog.naver.com/xxx/123" -k "유자차"

# 이미지 생성 건너뛰기
python main.py generate --no-ref -k "유자차" --skip-images
```

## 프로젝트 구조

```
blog_gen/
├── main.py              # CLI 진입점
├── config.py            # 설정 관리
├── src/
│   ├── scraper.py       # 웹 크롤링
│   ├── llm_client.py    # GPT-4 연동
│   ├── image_generator.py # DALL-E 연동
│   └── prompts/         # 프롬프트 템플릿
└── output/              # 생성된 결과물
```

## 라이선스

MIT
