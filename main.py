"""Main entry point for Blog Automation System."""

import asyncio
from datetime import datetime
from pathlib import Path

import typer
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn

from config import get_settings
from src.scraper import scrape_multiple_blogs
from src.llm_client import BlogGenerator
from src.image_generator import ImageGenerator

app = typer.Typer(help="티바인 블로그 자동화 시스템")
console = Console()


@app.command()
def generate(
    urls: list[str] = typer.Argument(None, help="참고할 블로그 URL들 (선택)"),
    keyword: str = typer.Option("유자차", "--keyword", "-k", help="메인 타겟 키워드"),
    sub_keywords: str = typer.Option("", "--sub", "-s", help="서브 키워드 (쉼표 구분)"),
    skip_images: bool = typer.Option(False, "--skip-images", help="이미지 생성 건너뛰기"),
    output_name: str = typer.Option("", "--output", "-o", help="출력 파일명"),
    no_ref: bool = typer.Option(False, "--no-ref", help="레퍼런스 없이 생성")
):
    """
    블로그 글 생성.
    
    Examples:
        # 레퍼런스 없이 생성
        python main.py generate --no-ref -k "저당 유자차"
        
        # 레퍼런스 URL 사용
        python main.py generate "https://blog.naver.com/xxx" -k "유자차"
    """
    asyncio.run(_generate_async(urls, keyword, sub_keywords, skip_images, output_name, no_ref))


async def _generate_async(
    urls: list[str] | None,
    keyword: str,
    sub_keywords: str,
    skip_images: bool,
    output_name: str,
    no_ref: bool = False
):
    """비동기 생성 로직."""
    settings = get_settings()
    output_dir = settings.output_dir
    output_dir.mkdir(parents=True, exist_ok=True)
    
    sub_kw_list = [k.strip() for k in sub_keywords.split(",") if k.strip()] if sub_keywords else None
    
    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console
    ) as progress:
        
        reference_texts = []
        
        # 레퍼런스 URL이 있는 경우 크롤링
        if urls and not no_ref:
            task = progress.add_task("📥 블로그 크롤링 중...", total=None)
            scraped = await scrape_multiple_blogs(urls)
            
            if scraped:
                console.print(f"[green]✓ {len(scraped)}개 블로그 크롤링 완료[/green]")
                for blog in scraped:
                    console.print(f"  - {blog['title'][:30]}...")
                reference_texts = [blog["content"] for blog in scraped]
            else:
                console.print("[yellow]⚠️ 크롤링 실패, 레퍼런스 없이 진행합니다.[/yellow]")
        else:
            console.print("[cyan]ℹ️ 레퍼런스 없이 생성합니다.[/cyan]")
        
        # Step 2: 글 생성
        task = progress.add_task("✍️ 블로그 글 생성 중...", total=None)
        
        generator = BlogGenerator()
        result = await generator.generate_blog(reference_texts, keyword, sub_kw_list)
        
        console.print(f"[green]✓ 글 생성 완료: {result['title']}[/green]")
        
        # Step 3: 이미지 생성
        image_paths = []
        if not skip_images and result.get("image_prompts"):
            progress.update(task, description="🎨 이미지 생성 중...")
            
            img_generator = ImageGenerator()
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            
            try:
                image_paths = await img_generator.generate_blog_images(
                    result["image_prompts"],
                    prefix=f"blog_{timestamp}"
                )
                console.print(f"[green]✓ {len(image_paths)}개 이미지 생성 완료[/green]")
            except Exception as e:
                console.print(f"[yellow]⚠️ 이미지 생성 실패: {e}[/yellow]")
        
        progress.update(task, description="💾 결과 저장 중...")
    
    # 결과 저장
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    filename = output_name if output_name else f"blog_{timestamp}"
    output_path = output_dir / f"{filename}.md"
    
    with open(output_path, "w", encoding="utf-8") as f:
        f.write(f"# {result['title']}\n\n")
        f.write(f"> 메타 디스크립션: {result['meta_description']}\n\n")
        f.write(f"> 태그: {', '.join(result['tags'])}\n\n")
        f.write("---\n\n")
        f.write(result['content'])
        f.write("\n\n---\n\n")
        f.write("## 이미지 프롬프트\n\n")
        for i, prompt in enumerate(result.get('image_prompts', []), 1):
            f.write(f"**[IMAGE_{i}]**: {prompt}\n\n")
        
        if image_paths:
            f.write("\n## 생성된 이미지\n\n")
            for path in image_paths:
                f.write(f"![{path.name}]({path})\n\n")
    
    # 결과 출력
    console.print()
    console.print(Panel(
        f"[bold green]✅ 생성 완료![/bold green]\n\n"
        f"📄 파일: {output_path}\n"
        f"📝 제목: {result['title']}\n"
        f"🖼️ 이미지: {len(image_paths)}개",
        title="결과"
    ))
    
    # 미리보기
    console.print("\n[bold]📋 본문 미리보기[/bold]")
    console.print("-" * 50)
    preview = result['content'][:500] + "..." if len(result['content']) > 500 else result['content']
    console.print(preview)


@app.command()
def test_scrape(
    url: str = typer.Argument(..., help="테스트할 블로그 URL")
):
    """블로그 크롤링 테스트."""
    asyncio.run(_test_scrape_async(url))


async def _test_scrape_async(url: str):
    """크롤링 테스트."""
    from src.scraper import scrape_blog
    
    console.print(f"🔍 크롤링 중: {url}")
    
    try:
        result = await scrape_blog(url)
        console.print(Panel(
            f"[bold]제목[/bold]: {result['title']}\n\n"
            f"[bold]본문 (처음 500자)[/bold]:\n{result['content'][:500]}...",
            title="크롤링 결과"
        ))
    except Exception as e:
        console.print(f"[red]❌ 크롤링 실패: {e}[/red]")


if __name__ == "__main__":
    app()
