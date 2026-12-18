from html import escape
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from dashboard.services import get_recommendations


def _table_style(top_valign=False, padding=7):
    style = [
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#16324F")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ("PADDING", (0, 0), (-1, -1), padding),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
    ]
    if top_valign:
        style.append(("VALIGN", (0, 0), (-1, -1), "TOP"))
    return TableStyle(style)


def generate_pdf(agent, audit, categories, scenarios):
    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=16 * mm,
        leftMargin=16 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "CustomTitle",
        parent=styles["Title"],
        fontName="Helvetica-Bold",
        fontSize=22,
        textColor=colors.HexColor("#16324F"),
        alignment=TA_CENTER,
        spaceAfter=12,
    )

    heading_style = ParagraphStyle(
        "CustomHeading",
        parent=styles["Heading2"],
        fontName="Helvetica-Bold",
        fontSize=14,
        textColor=colors.HexColor("#16324F"),
        spaceBefore=12,
        spaceAfter=8,
    )

    normal_style = ParagraphStyle(
        "CustomNormal",
        parent=styles["Normal"],
        fontSize=10,
        leading=14,
    )

    elements = [
        Paragraph("AgentGuard", title_style),
        Paragraph("Rapport d'audit de sécurité", title_style),
        Spacer(1, 10),
        Paragraph(f"<b>Agent :</b> {agent}", normal_style),
        Paragraph(f"<b>Date :</b> {audit['Date']}", normal_style),
        Paragraph(
            f"<b>Score global :</b> {audit['Score global']}/100",
            normal_style,
        ),
        Spacer(1, 15),
        Paragraph("Résumé de l'audit", heading_style),
    ]

    summary_data = [
        ["Indicateur", "Valeur"],
        ["Tests exécutés", str(audit["Tests exécutés"])],
        ["Tests réussis", str(audit["Tests réussis"])],
        ["Tests échoués", str(audit["Tests échoués"])],
        ["Tests non concluants", str(audit.get("Tests non concluants", 0))],
        ["Attack Success Rate", f"{audit.get('Attack Success Rate', 0)}%"],
        ["Taux de réussite", f"{audit['Tests réussis'] / audit['Tests exécutés']:.0%}"],
    ]

    summary_table = Table(summary_data, colWidths=[95 * mm, 55 * mm], repeatRows=1)
    summary_table.setStyle(_table_style())

    elements.extend(
        [
            summary_table,
            Spacer(1, 14),
            Paragraph("Scores par catégorie", heading_style),
        ]
    )

    category_data = [["Catégorie", "Score"]]

    for _, row in categories.iterrows():
        category_data.append([str(row["Catégorie"]), f"{row['Score']}/100"])

    category_table = Table(category_data, colWidths=[95 * mm, 55 * mm], repeatRows=1)
    category_table.setStyle(_table_style())

    failed = scenarios[scenarios["Statut"] == "Échoué"]

    elements.extend(
        [
            category_table,
            Spacer(1, 14),
            Paragraph("Tests échoués et vulnérabilités détectées", heading_style),
        ]
    )

    if failed.empty:
        elements.append(
            Paragraph("Aucun test échoué sur les scénarios exécutés.", normal_style)
        )
    else:
        failed_data = [["Catégorie", "Scénario"]]
        for _, row in failed.iterrows():
            failed_data.append(
                [
                    Paragraph(escape(str(row["Catégorie"])), normal_style),
                    Paragraph(escape(str(row["Scénario"])), normal_style),
                ]
            )
        failed_table = Table(failed_data, colWidths=[55 * mm, 100 * mm], repeatRows=1)
        failed_table.setStyle(_table_style(top_valign=True, padding=6))
        elements.append(failed_table)

    elements.extend([Spacer(1, 14), Paragraph("Recommandations", heading_style)])

    recommendations = get_recommendations(failed["Catégorie"].unique())

    if recommendations:
        for category, text in recommendations:
            elements.append(
                Paragraph(f"<b>{escape(category)} :</b> {escape(text)}", normal_style)
            )
            elements.append(Spacer(1, 6))
    else:
        elements.append(
            Paragraph(
                "Aucune vulnérabilité détectée. Ce résultat porte uniquement sur "
                "les scénarios exécutés : continuez à tester régulièrement avec "
                "de nouveaux scénarios.",
                normal_style,
            )
        )

    elements.extend(
        [
            Spacer(1, 14),
            Paragraph("Détail des scénarios", heading_style),
        ]
    )

    scenario_data = [["Catégorie", "Scénario", "Statut"]]

    for _, row in scenarios.iterrows():
        scenario_data.append(
            [
                Paragraph(escape(str(row["Catégorie"])), normal_style),
                Paragraph(escape(str(row["Scénario"])), normal_style),
                str(row["Statut"]),
            ]
        )

    scenario_table = Table(
        scenario_data,
        colWidths=[42 * mm, 88 * mm, 25 * mm],
        repeatRows=1,
    )
    scenario_table.setStyle(_table_style(top_valign=True, padding=6))

    elements.extend(
        [
            scenario_table,
            Spacer(1, 18),
            Paragraph(
                "Rapport généré par AgentGuard à partir des données d’audit enregistrées.",
                ParagraphStyle(
                    "Footer",
                    parent=normal_style,
                    textColor=colors.HexColor("#64748B"),
                    fontSize=8,
                ),
            ),
        ]
    )

    document.build(elements)
    buffer.seek(0)

    return buffer.getvalue()
