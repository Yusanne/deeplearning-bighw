"""Export one cue sheet and the corresponding rehearsal slides for each speaker."""

from pathlib import Path

import pymupdf as pdf

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "分人汇报"
SPEAKERS = (("张轩晨", 1, 4), ("潘雨萱", 5, 9))


def export(source, start, end, title):
    """Copy an inclusive, one-based page range, keeping its original slide numbers."""
    with pdf.open() as part:
        part.insert_pdf(source, from_page=start - 1, to_page=end - 1, links=False)
        # Beamer uses named destinations. Resolve only those in this excerpt.
        for index, page in enumerate(part):
            for link in source[start - 1 + index].get_links():
                target = link.get("page", -1)
                if link["kind"] == pdf.LINK_URI:
                    page.insert_link({"kind": pdf.LINK_URI, "from": link["from"], "uri": link["uri"]})
                elif start - 1 <= target < end:
                    page.insert_link({"kind": pdf.LINK_GOTO, "from": link["from"],
                                      "page": target - start + 1, "to": pdf.Point(0, 0)})
        part.set_metadata({"title": title, "author": "张轩晨、潘雨萱"})
        if len(part) > 1:
            part.set_page_labels([{"startpage": 0, "style": "D", "firstpagenum": start}])
        part.set_toc([[1, label, n - start + 1] for _, label, n in source.get_toc()
                      if start <= n <= end])
        part.save(OUT / f"{title}.pdf", garbage=4, deflate=True, no_new_id=True)


def main():
    with pdf.open(ROOT / "深度学习学术汇报_蓝色简约.pdf") as deck, pdf.open(ROOT / "汇报提词卡.pdf") as cards:
        if len(cards) != len(SPEAKERS) or len(deck) != 15:
            raise ValueError("Check the speaker assignments after changing the page count.")
        OUT.mkdir(exist_ok=True)
        for i, (name, first, last) in enumerate(SPEAKERS, 1):
            text = "".join(cards[i - 1].get_text().split())
            if name not in text or not all(f"第{n}页" in text for n in range(first, last + 1)):
                raise ValueError(f"Check the cue sheet for {name}.")
            export(cards, i, i, f"{name}_提词卡")
            export(deck, first, last, f"{name}_第{first}至{last}页")


if __name__ == "__main__":
    main()
