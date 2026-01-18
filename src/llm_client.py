"""OpenAI LLM client for blog content generation."""

from pathlib import Path

from openai import AsyncOpenAI

from config import get_settings, ProductInfo


class BlogGenerator:
    """블로그 글 생성기."""
    
    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.gpt_model
        self.prompts_dir = settings.prompts_dir
        
    def _load_prompt(self, filename: str) -> str:
        """프롬프트 파일 로드."""
        path = self.prompts_dir / filename
        if path.exists():
            return path.read_text(encoding="utf-8")
        return ""
    
    async def generate_blog(
        self,
        reference_texts: list[str],
        keyword: str,
        sub_keywords: list[str] | None = None,
        product: ProductInfo | None = None
    ) -> dict:
        """
        참고 텍스트를 기반으로 블로그 글 생성.
        
        Args:
            reference_texts: 참고할 블로그 본문 리스트
            keyword: 메인 타겟 키워드
            sub_keywords: 서브 키워드 리스트
            product: 제품 정보 (기본: 티바인 저당 유자차)
            
        Returns:
            dict with 'title', 'content', 'meta_description', 'tags', 'image_prompts'
        """
        if product is None:
            product = ProductInfo()
        
        system_prompt = self._load_prompt("system.txt")
        user_prompt = self._build_user_prompt(
            reference_texts, keyword, sub_keywords, product
        )
        
        response = await self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt}
            ],
            temperature=0.7,
            max_tokens=4000
        )
        
        content = response.choices[0].message.content
        
        # 결과 파싱
        return self._parse_response(content)
    
    def _build_user_prompt(
        self,
        reference_texts: list[str],
        keyword: str,
        sub_keywords: list[str] | None,
        product: ProductInfo
    ) -> str:
        """사용자 프롬프트 구성."""
        
        # 참고 텍스트 결합
        ref_section = "\n\n---\n\n".join([
            f"[참고 블로그 {i+1}]\n{text[:2000]}"  # 토큰 제한
            for i, text in enumerate(reference_texts)
        ])
        
        sub_kw = ", ".join(sub_keywords) if sub_keywords else "없음"
        features = ", ".join(product.key_features)
        
        return f"""[참고 자료]
{ref_section}

[태스크]
위 참고 자료의 **문체와 구성 스타일만** 참고하여,
"{keyword}"를 주제로 새로운 블로그 글을 작성해주세요.

[타겟 키워드]
- 메인: {keyword}
- 서브: {sub_kw}

[제품 정보]
- 제품명: {product.name}
- 특징: {features}
- 타겟: {product.target_audience}

[필수 구조 - 두괄식]

### 1. 후킹 (도입부) - 3~4문장
- 독자의 문제/니즈를 정확히 짚기
- 공감 유도하는 질문이나 상황 제시
- "나도 그랬는데..." 식의 경험담

### 2. 본문 (설명) - 500~700자
- {keyword}의 효능/특징 설명
- 구체적 숫자와 근거 제시
- 자연스럽게 "저당" 필요성 연결
- 중간에 이미지 삽입 위치 [IMAGE_1], [IMAGE_2] 표시

### 3. 추천 (클로징) - 200~300자
- 자연스러운 제품 언급 ({product.name})
- 직접 마셔본 후기처럼 작성
- 구매 링크 없이 호기심만 유발
- 마지막 이미지 위치 [IMAGE_3] 표시

[출력 형식]
아래 형식으로 정확히 출력해주세요:

## 제목
(제목)

## 본문
(본문 내용 - [IMAGE_1], [IMAGE_2], [IMAGE_3] 위치 포함)

## 메타 디스크립션
(160자 이내)

## 태그
(쉼표로 구분된 10개 태그)

## 이미지 프롬프트
[IMAGE_1]: (영문 DALL-E 프롬프트)
[IMAGE_2]: (영문 DALL-E 프롬프트)
[IMAGE_3]: (영문 DALL-E 프롬프트)
"""
    
    def _parse_response(self, content: str) -> dict:
        """LLM 응답 파싱."""
        sections = {
            "title": "",
            "content": "",
            "meta_description": "",
            "tags": [],
            "image_prompts": []
        }
        
        current_section = None
        lines = content.split("\n")
        buffer = []
        
        for line in lines:
            if line.startswith("## 제목"):
                if current_section and buffer:
                    sections[current_section] = "\n".join(buffer).strip()
                current_section = "title"
                buffer = []
            elif line.startswith("## 본문"):
                if current_section and buffer:
                    sections[current_section] = "\n".join(buffer).strip()
                current_section = "content"
                buffer = []
            elif line.startswith("## 메타 디스크립션"):
                if current_section and buffer:
                    sections[current_section] = "\n".join(buffer).strip()
                current_section = "meta_description"
                buffer = []
            elif line.startswith("## 태그"):
                if current_section and buffer:
                    sections[current_section] = "\n".join(buffer).strip()
                current_section = "tags"
                buffer = []
            elif line.startswith("## 이미지 프롬프트"):
                if current_section and buffer:
                    if current_section == "tags":
                        sections["tags"] = [t.strip() for t in "\n".join(buffer).strip().split(",")]
                    else:
                        sections[current_section] = "\n".join(buffer).strip()
                current_section = "image_prompts"
                buffer = []
            elif current_section:
                buffer.append(line)
        
        # 마지막 섹션 처리
        if current_section and buffer:
            if current_section == "tags":
                sections["tags"] = [t.strip() for t in "\n".join(buffer).strip().split(",")]
            elif current_section == "image_prompts":
                # 이미지 프롬프트 파싱
                prompts_text = "\n".join(buffer)
                import re
                prompts = re.findall(r'\[IMAGE_\d+\]:\s*(.+?)(?=\[IMAGE_|$)', prompts_text, re.DOTALL)
                sections["image_prompts"] = [p.strip() for p in prompts]
            else:
                sections[current_section] = "\n".join(buffer).strip()
        
        return sections


# 편의 함수
async def generate_blog(
    reference_texts: list[str],
    keyword: str,
    sub_keywords: list[str] | None = None
) -> dict:
    """블로그 글 생성 편의 함수."""
    generator = BlogGenerator()
    return await generator.generate_blog(reference_texts, keyword, sub_keywords)
