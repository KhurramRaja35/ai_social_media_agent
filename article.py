import httpx
from bs4 import BeautifulSoup


def extract_article_text(url: str) -> str:
    # Link se article ka text nikalta hai (agar user ne URL diya ho).
    response = httpx.get(
        url,
        headers={"User-Agent": "Mozilla/5.0 CodeCraftsAgent/1.0"},
        timeout=20.0,
        follow_redirects=True,
    )
    response.raise_for_status()  # 404 ya 500 aaye to yahin ruk jao

    soup = BeautifulSoup(response.text, "html.parser")
    # Script, menu, footer jaisi faltu cheezein hata do.
    for tag in soup(["script", "style", "nav", "footer", "header", "noscript"]):
        tag.decompose()

    text = " ".join(soup.stripped_strings)
    if len(text) < 100:
        raise ValueError("Not enough readable article text. Paste the source text instead.")
    return text[:12000]  # model ko bohat lamba text nahi dena
