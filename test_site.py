"""Offline acceptance checks for the generated site and the author's publishing flow."""
import re
import shutil
import tempfile
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from build import ROOT, generate


class Links(HTMLParser):
    def __init__(self):
        super().__init__()
        self.refs, self.ids = [], []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if "id" in attrs:
            self.ids.append(attrs["id"])
        for key in ("href", "src"):
            if key in attrs:
                self.refs.append(attrs[key])


class SiteChecks(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)
        self.example = self.base / "examples"
        shutil.copytree(ROOT / "examples", self.example)
        self.demo = self.base / "preview"
        generate(self.example, self.demo, demo=True)

    def read(self, page):
        return (self.demo / page).read_text(encoding="utf-8")

    def links(self, output):
        docs = {}
        for page in output.rglob("*.html"):
            parser = Links()
            parser.feed(page.read_text(encoding="utf-8"))
            self.assertEqual(len(parser.ids),len(set(parser.ids)),page)
            docs[page.resolve()] = parser
        for page, data in docs.items():
            for ref in data.refs:
                url = urlsplit(ref)
                if url.scheme:
                    self.assertIn(url.scheme,("https","http","mailto"),ref)
                    continue
                self.assertFalse(url.netloc or url.path.startswith("/"),ref)
                target = (page.parent / url.path).resolve() if url.path else page
                self.assertTrue(target.is_relative_to(output.resolve()) and target.is_file(),(page,ref))
                if url.fragment:
                    self.assertIn(url.fragment,docs[target].ids)

    def test_every_static_link_and_fragment(self):
        self.links(self.demo)
        output = self.base / "dist"
        generate(ROOT / "content", output)
        self.links(output)

    def test_demo_is_never_included_automatically(self):
        output = self.base / "dist"
        blank = self.base / "blank"
        blank.mkdir()
        (blank / "posts").mkdir()
        config = (self.example / "site.toml").read_text(encoding="utf-8")
        config = config.replace('pick = "one-source"', 'pick = ""')
        (blank / "site.toml").write_text(config,encoding="utf-8")
        self.assertEqual(generate(blank,output),0)
        self.assertFalse((output / "posts").exists())
        for prefix in ("", "en/"):
            home = (output / prefix / "index.html").read_text(encoding="utf-8")
            for sample in ("mailto:", "short-note", 'class="preview"', "noindex", "data-slot=", 'class="pair"'):
                self.assertNotIn(sample,home)
            self.assertIn('href="blog.html"',home)
            self.assertIn('href="note.html"', (output / prefix / "blog.html").read_text(encoding="utf-8"))
        for html in self.demo.rglob("*.html"):
            source = html.read_text(encoding="utf-8")
            self.assertIn('class="preview"',source)
            self.assertIn('noindex,nofollow',source)

    def test_home_and_filters(self):
        for prefix in ("", "en/"):
            home = self.read(prefix + "index.html")
            self.assertIn('one-source.html', home.split('data-slot="pick"')[1].split('data-slot="latest"')[0])
            self.assertIn('short-note.html', home.split('data-slot="latest"')[1])
            expected = {"blog":["short-note","one-source","bookmarks"],"essay":["one-source"],"note":["short-note","bookmarks"]}
            for page, slugs in expected.items():
                source = self.read(prefix+page+".html")
                self.assertEqual(re.findall(r'posts/([a-z-]+)\.html',source),slugs)
                self.assertIn(f'href="{page}.html" aria-current="page"',source)
            self.assertEqual(home.count("<li>"),2)
            self.assertEqual(self.read(prefix+"about.html").count("<li>"),3)

    def test_bilingual_interface_original_posts(self):
        self.assertIn('href="en/index.html"',self.read("index.html"))
        self.assertIn('href="../index.html"',self.read("en/index.html"))
        self.assertIn('href="en/about.html"',self.read("about.html"))
        self.assertIn('href="../about.html"',self.read("en/about.html"))
        self.assertIn("A small case for plain links",self.read("blog.html"))
        self.assertIn("给慢一点的写作留个位置",self.read("en/blog.html"))
        self.assertTrue(self.read("posts/bookmarks.html").startswith('<!doctype html>\n<html lang="en">'))

    def test_article_formatting_and_mark(self):
        page = self.read("posts/one-source.html")
        for snippet in ("<h2>",'<pre><code class="language-python">','<a href="https://pages.github.com/">','<blockquote>'):
            self.assertIn(snippet,page)
        for prefix in ("", "en/"):
            home = self.read(prefix + "index.html")
            self.assertEqual(home.count('class="seal"'), 1)
            footer = home.split("<footer>")[1]
            self.assertIn("Renee French", footer)
            self.assertIn('href="https://go.dev/blog/gopher"', footer)
            self.assertIn('href="https://creativecommons.org/licenses/by/4.0/"', footer)
        for fragment in ('class="seal"', 'class="art-credit"', "<aside", "<script"):
            self.assertNotIn(fragment,page)

    def test_latest_is_dynamic_and_drafts_stay_out(self):
        post = self.example / "posts" / "new-note.md"
        raw = (self.example / "posts" / "short-note.md").read_text(encoding="utf-8")
        post.write_text(raw.replace("2026-11-02","2026-12-12"),encoding="utf-8")
        first = self.base / "changed"
        generate(self.example,first)
        home = (first / "index.html").read_text(encoding="utf-8")
        self.assertIn("new-note.html",home.split('data-slot="latest"')[1])
        self.assertIn("one-source.html",home.split('data-slot="pick"')[1])
        post.write_text(raw.replace("draft = false","draft = true"),encoding="utf-8")
        second = self.base / "hidden"
        generate(self.example,second)
        self.assertFalse((second / "posts" / "new-note.html").exists())
        self.assertNotIn("new-note.html",(second / "blog.html").read_text(encoding="utf-8"))

    def test_only_publish_referenced_images(self):
        posts = self.example / "posts"
        assets = posts / "assets"
        assets.mkdir()
        (assets / "image.png").write_bytes(b"article image")
        (assets / "private.jpg").write_bytes(b"draft image")
        note = posts / "short-note.md"
        raw = note.read_text(encoding="utf-8")
        note.write_text(raw + "\n\n[![photo](assets/image.png)](assets/image.png)\n", encoding="utf-8")
        (posts / "draft.md").write_text(raw.replace("draft = false", "draft = true")
                                       + "\n\n![](assets/private.jpg)\n", encoding="utf-8")
        out = self.base / "with-images"
        generate(self.example, out)
        self.links(out)
        self.assertEqual((out / "posts/assets/image.png").read_bytes(), b"article image")
        self.assertFalse((out / "posts/assets/private.jpg").exists())

    def test_missing_post_image_fails_build(self):
        note = self.example / "posts" / "short-note.md"
        with note.open("a", encoding="utf-8") as stream:
            stream.write("\n\n![photo](assets/missing.jpg)\n")
        with self.assertRaisesRegex(ValueError, "missing.jpg"):
            generate(self.example, self.base / "missing-image")

    def test_nonexistent_pick_fails_loudly(self):
        (self.example / "posts" / "one-source.md").unlink()
        with self.assertRaisesRegex(ValueError,"pick"):
            generate(self.example,self.base / "invalid")

    def test_first_publication_without_a_pick(self):
        config = self.example / "site.toml"
        config.write_text(config.read_text(encoding="utf-8").replace('pick = "one-source"', 'pick = ""'), encoding="utf-8")
        out = self.base / "without-pick"
        generate(self.example, out)
        for prefix in ("", "en/"):
            page = (out / prefix / "index.html").read_text(encoding="utf-8")
            self.assertNotIn('data-slot="pick"', page)
            self.assertIn('data-slot="latest"', page)
            self.assertIn('short-note.html', page)

    def test_profile_and_public_links(self):
        config = self.example / "site.toml"
        raw = '''name = "Test"
github = "https://github.com/example"
email = "contact@example.com"
x = "sample_handle"
wechat = "example-id"
pick = ""
'''
        for lang in ("zh", "en"):
            raw += f'''
[{lang}]
intro = "Intro"
bio = "Bio"
interests = ["Music"]
[[{lang}.experience]]
period = "2026"
title = "Sample"
icon = "cubesandbox"
status = "Merged"
detail = "Description"
highlight = "Regression measurements"
more = "Extra detail"
links = [
  {{label="First", url="https://example.com/first"}},
  {{label="Second", url="https://example.com/second"}},
]
[[{lang}.experience]]
period = "2026"
title = "Example"
icon = "dify"
detail = "Another contribution"
'''
        config.write_text(raw, encoding="utf-8")
        out = self.base / "with-links"
        generate(self.example, out)
        for prefix in ("", "en/"):
            home = (out / prefix / "index.html").read_text(encoding="utf-8")
            about = (out / prefix / "about.html").read_text(encoding="utf-8")
            self.assertNotIn("mailto:", home)
            hero = home.split('class="hero">')[1].split('</section>')[0]
            self.assertIn('href="https://github.com/example"', hero)
            self.assertIn('class="app-icon icon-github"', hero)
            self.assertIn('href="mailto:contact@example.com"', about)
            self.assertIn('href="https://x.com/sample_handle"', about)
            self.assertIn('@sample_handle', about)
            self.assertIn('example-id', about)
            for app in ("github", "email", "x", "wechat"):
                self.assertIn(f'class="app-icon icon-{app}" aria-hidden="true"', about)
            for page in (home, about):
                self.assertIn('href="https://example.com/first"', page)
                for app in ("cubesandbox", "dify"):
                    self.assertEqual(page.count(f'class="app-icon icon-{app}" aria-hidden="true"'), 1)
                self.assertIn("Merged", page)
                self.assertIn("Regression measurements", page)
            for item in ("Music", "Extra detail", "https://example.com/second"):
                self.assertIn(item, about)
                self.assertNotIn(item, home)
        config.write_text(raw.replace("https://example.com/second","http://example.com/second"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            generate(self.example, self.base / "invalid")
        config.write_text(raw.replace("sample_handle","invalid/handle"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "X handle"):
            generate(self.example, self.base / "invalid-x")

    def test_projects_and_interests_are_separate_from_contributions(self):
        config = self.example / "site.toml"
        raw = config.read_text(encoding="utf-8")
        for lang in ("zh", "en"):
            raw += f'''
[{lang}.interests]
School = "Sample university"
[[{lang}.projects]]
period = "2026"
title = "Sandbox demo"
icon = "howagentic-go"
detail = "Short project summary"
more = "Longer project description"
links = [{{label="Repository", url="https://example.com/repo"}}]
'''
        config.write_text(raw, encoding="utf-8")
        out = self.base / "profile"
        generate(self.example, out)
        for prefix, heading in (("", "项目经历"), ("en/", "Projects")):
            home = (out / prefix / "index.html").read_text(encoding="utf-8")
            about = (out / prefix / "about.html").read_text(encoding="utf-8")
            for page in (home, about):
                contributions, projects = page.split(f"<h2>{heading}</h2>")
                self.assertIn('class="cv"', contributions)
                self.assertNotIn("Sandbox demo", contributions)
                self.assertIn("Sandbox demo", projects)
                self.assertIn('class="app-icon icon-howagentic-go" aria-hidden="true"', projects)
                self.assertIn("Short project summary", projects)
                self.assertIn('href="https://example.com/repo"', projects)
            for text in ("Sample university", "Longer project description"):
                self.assertNotIn(text, home)
                self.assertIn(text, about)
        config.write_text(raw.replace("https://example.com/repo", "http://example.com/repo"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "HTTPS"):
            generate(self.example, self.base / "invalid-project")


if __name__ == "__main__":
    unittest.main()
