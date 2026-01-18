"""Web scraper for Naver Blog content extraction."""

import re
from urllib.parse import urlparse, parse_qs

import httpx
from bs4 import BeautifulSoup


async def scrape_blog(url: str) -> dict:
    """
    네이버 블로그 URL에서 본문 텍스트를 추출합니다.
    
    Args:
        url: 네이버 블로그 URL (PC or Mobile)
        
    Returns:
        dict with 'title', 'content', 'url'
    """
    # URL 정규화 (모바일 → PC iframe URL)
    iframe_url = _get_iframe_url(url)
    
    async with httpx.AsyncClient(
        headers={
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        },
        follow_redirects=True
    ) as client:
        response = await client.get(iframe_url)
        response.raise_for_status()
        
    soup = BeautifulSoup(response.text, "lxml")
    
    # 제목 추출
    title = _extract_title(soup)
    
    # 본문 추출
    content = _extract_content(soup)
    
    return {
        "title": title,
        "content": content,
        "url": url
    }


def _get_iframe_url(url: str) -> str:
    """네이버 블로그 iframe URL 생성."""
    parsed = urlparse(url)
    
    # 이미 PostView URL인 경우
    if "PostView" in url:
        return url
    
    # blog.naver.com/blogId/postNo 형식
    if "blog.naver.com" in parsed.netloc:
        path_parts = parsed.path.strip("/").split("/")
        if len(path_parts) >= 2:
            blog_id, post_no = path_parts[0], path_parts[1]
            return f"https://blog.naver.com/PostView.naver?blogId={blog_id}&logNo={post_no}"
    
    # m.blog.naver.com 모바일 형식
    if "m.blog.naver.com" in parsed.netloc:
        path_parts = parsed.path.strip("/").split("/")
        if len(path_parts) >= 2:
            blog_id, post_no = path_parts[0], path_parts[1]
            return f"https://blog.naver.com/PostView.naver?blogId={blog_id}&logNo={post_no}"
    
    return url


def _extract_title(soup: BeautifulSoup) -> str:
    """블로그 제목 추출."""
    # 다양한 제목 선택자 시도
    selectors = [
        ".se-title-text",           # 스마트에디터 3
        ".pcol1 .itemSubjectBol498",  # 구버전
        ".se_title",                # 스마트에디터 2
        "title"
    ]
    
    for selector in selectors:
        element = soup.select_one(selector)
        if element:
            return element.get_text(strip=True)
    
    return "제목 없음"


def _extract_content(soup: BeautifulSoup) -> str:
    """블로그 본문 텍스트 추출 (광고/이미지 제거)."""
    # 본문 컨테이너 찾기
    content_selectors = [
        ".se-main-container",       # 스마트에디터 3
        "#postViewArea",            # 구버전
        ".se_component_wrap",       # 스마트에디터 2
    ]
    
    content_elem = None
    for selector in content_selectors:
        content_elem = soup.select_one(selector)
        if content_elem:
            break
    
    if not content_elem:
        return ""
    
    # 불필요한 요소 제거
    for tag in content_elem.select("script, style, .og-container, .se-oglink"):
        tag.decompose()
    
    # 텍스트 추출 및 정리
    text = content_elem.get_text(separator="\n", strip=True)
    
    # 연속 줄바꿈 정리
    text = re.sub(r"\n{3,}", "\n\n", text)
    
    return text.strip()


async def scrape_multiple_blogs(urls: list[str]) -> list[dict]:
    """여러 블로그 URL을 동시에 크롤링."""
    import asyncio
    
    tasks = [scrape_blog(url) for url in urls]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    
    # 에러 필터링
    valid_results = []
    for i, result in enumerate(results):
        if isinstance(result, Exception):
            print(f"Failed to scrape {urls[i]}: {result}")
        else:
            valid_results.append(result)
    
    return valid_results
