"""Enonnay's small Markdown → HTML publisher. Run with Python 3.11+."""
from __future__ import annotations

import argparse
import datetime as dt
import posixpath
import re
import shutil
import tempfile
import tomllib
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from jinja2 import Environment, FileSystemLoader, StrictUndefined
from markdown import markdown
from markupsafe import Markup

ROOT = Path(__file__).resolve().parent
ENVS = ("zh", "en")
KINDS = ("all", "essay", "note")
LABEL = {
    "zh": {"home":"首页", "blog":"文章", "about":"关于", "all":"全部", "essay":"长文", "note":"短记",
           "pick":"精选文章", "latest":"最新更新", "cv":"经历", "projects":"项目经历", "interests":"学习与兴趣",
           "resume":"完整履历", "contact":"联系", "lang":"zh-CN"},
    "en": {"home":"Home", "blog":"Writing", "about":"About", "all":"All", "essay":"Essays", "note":"Notes",
           "pick":"Editor’s pick", "latest":"Latest", "cv":"Experience", "projects":"Projects", "interests":"Learning and interests",
           "resume":"Full résumé", "contact":"Contact", "lang":"en"},
}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def render_markdown(source):
    # Site Markdown is trusted author input, not visitor submissions.
    return Markup(markdown(source, extensions=["fenced_code", "tables", "sane_lists"]))


class PostImages(HTMLParser):
    """Collect only local images referenced by the published Markdown."""
    def __init__(self):
        super().__init__()
        self.paths = set()

    def handle_starttag(self, tag, attrs):
        if tag == "img":
            src = dict(attrs).get("src") or ""
            if src.startswith("assets/"):
                require(re.fullmatch(r"assets/[\w.-]+\.(?:png|jpe?g|gif|webp|avif)", src, re.I),
                        f"Invalid post image path: {src}")
                self.paths.add(src)


def load_posts(content):
    entries = []
    for file in sorted((content / "posts").glob("*.md")):
        source = file.read_text(encoding="utf-8-sig")
        match = re.match(r"\A\+\+\+\n(.*?)\n\+\+\+\n(.*)\Z", source, re.S)
        require(match, f"{file}: Markdown must start with +++ TOML +++")
        meta = tomllib.loads(match[1])
        require(isinstance(meta.get("draft"), bool), f"{file}: set draft = true or false")
        if meta["draft"]:
            continue
        require(re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*",file.stem),f"{file}: use a lowercase ASCII slug")
        require(meta.get("lang") in ENVS and meta.get("kind") in KINDS[1:],f"{file}: invalid lang or kind")
        require(type(meta.get("date")) is dt.date,f"{file}: use date = YYYY-MM-DD without quotes")
        for field in ("title", "summary"):
            require(isinstance(meta.get(field),str) and meta[field].strip(),f"{file}: missing {field}")
        require(match[2].strip(),f"{file}: empty post")
        entries.append({**meta, "slug":file.stem, "path":f"posts/{file.stem}.html",
                        "body":render_markdown(match[2])})
    return sorted(entries, key=lambda entry: entry["date"], reverse=True)


def urls(site):
    targets = [site["github"]]
    for lang in ENVS:
        for row in site[lang]["experience"] + site[lang].get("projects", []):
            for link in row.get("links", []):
                require(link.get("label", "").strip(), f"Missing link label in {lang} experience")
                targets.append(link["url"])
    for url in targets:
        parsed = urlsplit(url)
        require(parsed.scheme == "https" and parsed.hostname and parsed.username is None,
                "Profile and experience links must use public HTTPS URLs")
    if site["email"]:
        require(re.fullmatch(r"[^@\s?#&]+@[^@\s?#&]+\.[^@\s?#&]+", site["email"]),
                "Enter a valid public email or leave it blank")
    if site.get("x"):
        require(re.fullmatch(r"[a-zA-Z0-9_]+", site["x"]), "Enter the X handle without @ or leave it blank")


def generate(content, out, demo=False):
    site = tomllib.loads((content / "site.toml").read_text(encoding="utf-8-sig"))
    urls(site)
    posts = load_posts(content)
    choice = next((p for p in posts if p["slug"] == site["pick"]), None)
    require(not site["pick"] or choice, "pick must be a published post slug, or empty")
    latest = posts[0] if posts else None
    env = Environment(loader=FileSystemLoader(ROOT / "templates"), autoescape=True,
                      undefined=StrictUndefined, trim_blocks=True, lstrip_blocks=True)
    out.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(ROOT / "style.css", out / "style.css")
    (out / ".nojekyll").touch()

    def emit(template, path, lang, section, *, alternate=None, **data):
        prefix = "en/" if lang == "en" else ""
        def href(target):
            return posixpath.relpath(target, posixpath.dirname(path) or ".")
        def nav(target):
            return href(prefix + target)
        target = out / path
        target.parent.mkdir(parents=True, exist_ok=True)
        t = LABEL[lang]
        markup = env.get_template(template + ".html").render(
            site=site, profile=site[lang], zh=lang=="zh", t=t,
            href=href, nav=nav, alternate=alternate, section=section, demo=demo, languages=LABEL, **data)
        target.write_text(markup, encoding="utf-8", newline="\n")

    for lang in ENVS:
        prefix = "en/" if lang == "en" else ""
        other = "" if prefix else "en/"
        def page(template, filename, section, **data):
            emit(template, prefix + filename, lang, section, alternate=other + filename, **data)
        page("home", "index.html", "home", pick=choice, latest=latest)
        page("about", "about.html", "about")
        for kind in KINDS:
            selected = [p for p in posts if kind == "all" or p["kind"] == kind]
            filename = "blog.html" if kind == "all" else f"{kind}.html"
            page("blog",filename,"blog",posts=selected,filter=kind)
    images = PostImages()
    for post in posts:
        emit("post",post["path"],post["lang"],"blog",post=post)
        images.feed(str(post["body"]))
    images.close()
    for path in sorted(images.paths):
        src = content / "posts" / path
        require(src.is_file() and src.resolve().is_relative_to((content / "posts").resolve()),
                f"Missing or unsafe post image: {path}")
        dest = out / "posts" / path
        dest.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(src, dest)
    return len(posts)


def build(demo=False):
    content = ROOT / ("examples" if demo else "content")
    output = ROOT / ("preview" if demo else "dist")
    # A failed render never replaces a previously successful build.
    with tempfile.TemporaryDirectory(dir=ROOT) as temp:
        staged = Path(temp) / "output"
        count = generate(content, staged, demo)
        if output.exists():
            require((output / ".nojekyll").exists() and not output.is_symlink(),
                    f"{output} is not a generated directory; refusing to replace it.")
            shutil.rmtree(output)
        staged.rename(output)
    print(f"Built {output.name}/index.html ({count} posts, demo={demo})")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--demo", action="store_true", help="Render isolated examples into preview/")
    build(cli.parse_args().demo)
