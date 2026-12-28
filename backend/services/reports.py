from html import escape
from .maps import map_links


def report(record, rows, language):
    def t(ko, en):
        return ko if language=="ko" else en
    def e(value):
        return escape(str(value or ""))
    sections = []
    ordered = sorted(rows, key=lambda c: {"추천":0,"보류":1,"제외":2}.get(c["verdict"],3))
    for c in ordered:
        verdict = c["verdict"] or "미평가"
        translated = {"추천":"Recommended","보류":"On hold","제외":"Excluded","미평가":"Not assessed"}
        lines = [f'<h2>{e(c["name"])} · {e(c["domain"])}</h2>',
                 f'<p>{e(t(verdict,translated.get(verdict,verdict)))} — {e(c["reason"])}</p>']
        maps = map_links(c)
        lines.append(f'<p>{e(c.get("address"))} <a href="{e(maps["search"])}" target="_blank" '
                     f'rel="noreferrer">{t("Google 지도에서 검색","Search Google Maps")}</a></p>')
        if maps["directions"]:
            lines.append(f'<a href="{e(maps["directions"])}" target="_blank" '
                         f'rel="noreferrer">{t("길찾기","Directions")}</a>')
        if c["analysis"]:
            for label,key in [(t("적합성","Fit"),"fit"),(t("확인 필요","Risk"),"risk"),
                              (t("후속 질문","Follow-up"),"question")]:
                lines.append(f'<p>{label} · {e(c["analysis"][key])}</p>')
        lines.append('<h3>'+t("출처와 확인일","Sources and dates")+'</h3>')
        for r in c["evidence"]:
            link=e(r["url"])
            lines.append(f'<p>{e(r["checked_at"])} · {e(r["finding"])} '
                         f'<a rel="noreferrer" href="{link}">{link}</a></p>')
        if not c["evidence"]:
            lines.append(t("등록된 근거 없음","No recorded sources"))
        sections.append("<section>"+''.join(lines)+"</section>")
    top = [e(c["name"]) for c in ordered if c["verdict"]=="추천"][:2]
    summary = ', '.join(top) or t("없음","None")
    return (f'<!doctype html><html lang="{language}"><meta charset="utf-8">'
            '<meta name="viewport" content="width=device-width,initial-scale=1"><title>KTB</title>'
            '<link rel="stylesheet" href="/style.css"><main><article>'
            f'<h1>KTB · {t("거래처 조사 보고서","Partner research report")} #{record["id"]}</h1>'
            f'<p>{e(record["product"])} / {e(record["country"])} · {e(record["criteria"])}</p>'
            f'<p>{t("후보 수","Candidates")} · {len(rows)}</p>'
            f'<p>{t("우선 검토","Shortlist")} · {summary}</p>'
            + ''.join(sections) + '</article></main></html>')
