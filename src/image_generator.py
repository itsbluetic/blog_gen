"""DALL-E image generation client."""

import asyncio
from pathlib import Path

from openai import AsyncOpenAI

from config import get_settings


class ImageGenerator:
    """DALL-E 이미지 생성기."""
    
    def __init__(self):
        settings = get_settings()
        self.client = AsyncOpenAI(api_key=settings.openai_api_key)
        self.model = settings.dalle_model
        self.output_dir = settings.output_dir / "images"
        self.output_dir.mkdir(parents=True, exist_ok=True)
    
    async def generate_image(
        self,
        prompt: str,
        size: str = "1024x1024",
        quality: str = "standard"
    ) -> str:
        """
        DALL-E로 이미지 생성.
        
        Args:
            prompt: 이미지 생성 프롬프트 (영문)
            size: 이미지 크기 (1024x1024, 1792x1024, 1024x1792)
            quality: 품질 (standard, hd)
            
        Returns:
            이미지 URL
        """
        response = await self.client.images.generate(
            model=self.model,
            prompt=prompt,
            size=size,
            quality=quality,
            n=1
        )
        
        return response.data[0].url
    
    async def generate_and_save(
        self,
        prompt: str,
        filename: str,
        size: str = "1024x1024"
    ) -> Path:
        """
        이미지 생성 후 로컬에 저장.
        
        Args:
            prompt: 이미지 생성 프롬프트
            filename: 저장할 파일명 (확장자 제외)
            size: 이미지 크기
            
        Returns:
            저장된 이미지 경로
        """
        import httpx
        
        # 이미지 URL 획득
        image_url = await self.generate_image(prompt, size)
        
        # 이미지 다운로드
        async with httpx.AsyncClient() as client:
            response = await client.get(image_url)
            response.raise_for_status()
        
        # 저장
        output_path = self.output_dir / f"{filename}.png"
        output_path.write_bytes(response.content)
        
        return output_path
    
    async def generate_blog_images(
        self,
        prompts: list[str],
        prefix: str = "blog"
    ) -> list[Path]:
        """
        블로그용 이미지 여러 개 생성.
        
        Args:
            prompts: 이미지 프롬프트 리스트
            prefix: 파일명 접두사
            
        Returns:
            저장된 이미지 경로 리스트
        """
        tasks = [
            self.generate_and_save(prompt, f"{prefix}_image_{i+1}")
            for i, prompt in enumerate(prompts)
        ]
        
        return await asyncio.gather(*tasks)


# 편의 함수
async def generate_images(prompts: list[str], prefix: str = "blog") -> list[Path]:
    """이미지 생성 편의 함수."""
    generator = ImageGenerator()
    return await generator.generate_blog_images(prompts, prefix)
