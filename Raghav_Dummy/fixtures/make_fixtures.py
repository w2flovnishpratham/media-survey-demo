"""Write the two synthetic input workbooks. All comments are invented."""
from pathlib import Path

from openpyxl import Workbook

AGENCY = {
    "Awareness": [
        "The client team gave us a clear brief and answered questions the same day.",
        "Approvals were late twice, which pushed the launch schedule back.",
        "Planning workshops were helpful, but final sign-off on the budget was slow.",
        "We met the client once a month during this campaign.",
        "Feedback on the first concepts was thorough and easy to act on.",
        "Briefing documents were incomplete and we had to guess the audience.",
    ],
    "Product Launch": [
        "Product data arrived last minute and the artwork had to be redone.",
        "The client was responsive on every call in launch week.",
        "Too many people commented on the copy, so direction became confusing.",
        "Strong partnership between both teams on launch day.",
        "The client's vision was great, although timelines were rushed.",
        "Launch assets were delivered in three formats.",
    ],
    "Retention": [
        "The client shared valuable customer insights before we started.",
        "Access to campaign data was delayed by two weeks.",
        "Invoices were paid on time throughout the campaign.",
        "Email updates from the client were inconsistent.",
        "The client's analysis was insightful but reached us late.",
        "The loyalty segment list was refreshed in March.",
    ],
    "Digital Reach": [
        "The digital team was proactive in sharing dashboard access.",
        "Budget changes mid-campaign made planning difficult.",
        "Quick approvals on social visuals kept us moving.",
        "It was unclear who owned the final decision on spend.",
        "Meetings were well organised, but responses between them were slow.",
        "Two channels were added in the second quarter.",
    ],
}
CLIENT = {
    "Awareness": [
        "The creative concepts were impressive and fitted our brand.",
        "Weekly reports were thorough and easy to share internally.",
        "The video was excellent, but the first cut came late.",
        "Media costs went over budget in the second month.",
        "The campaign ran for eight weeks.",
        "The agency was proactive and called us before problems grew.",
    ],
    "Product Launch": [
        "The agency hit every deadline and the launch was smooth.",
        "The copy contained errors that our own team had to catch.",
        "Strong design work, although the timeline felt rushed.",
        "Launch day communication was excellent.",
        "We missed one press slot because of a delay in artwork.",
        "The launch covered four regions.",
    ],
    "Retention": [
        "Reporting was weak and did not explain why customers left.",
        "The agency's email designs were effective with existing customers.",
        "Data analysis was insightful and shaped our next plan.",
        "Responses to our questions were slow during holidays.",
        "The team is helpful, but cost updates are inconsistent.",
        "The contract was renewed in January.",
    ],
    "Digital Reach": [
        "The dashboard is clear and always up to date.",
        "Reach metrics were confusing and changed between reports.",
        "Great value for the spend on social channels.",
        "Creative ideas were strong, but reports were incomplete.",
        "Reliable account team who respond to every call.",
        "Display and search were both used.",
    ],
}


def main():
    out = Path(__file__).resolve().parent / "data"
    out.mkdir(exist_ok=True)
    for name, data in (("Agency_Comments.xlsx", AGENCY), ("Client_Comments.xlsx", CLIENT)):
        wb = Workbook()
        ws = wb.active
        ws.title = "Comments"
        ws.append(["Campaign", "Comment"])
        for campaign, comments in data.items():
            for comment in comments:
                ws.append([campaign, comment])
        ws.column_dimensions["A"].width, ws.column_dimensions["B"].width = 20, 90
        wb.save(out / name)


if __name__ == "__main__":
    main()
