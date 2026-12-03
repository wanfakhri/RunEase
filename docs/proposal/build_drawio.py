"""Build the editable draw.io versions of the RunEase ERD and flowchart.

The layout mirrors build_diagrams.py (the matplotlib renderer) so the
proposal keeps the same information and visual language. Open the .drawio
files in draw.io (File > Open) to edit, or run export_drawio.py to create
PNGs through the online draw.io editor.
"""

from pathlib import Path
from xml.sax.saxutils import quoteattr

BASE = Path(__file__).resolve().parent
OUT = BASE / "diagrams"
OUT.mkdir(parents=True, exist_ok=True)

NAVY = "#0B1220"
INK = "#1C2433"
SLATE = "#5C677D"
LIME = "#C9F04C"
MINT = "#E9F8C9"
PAPER = "#F7F9FC"
WHITE = "#FFFFFF"
BLUE = "#2F6FED"
AMBER = "#D98B0B"
RED = "#C94A4A"
GREEN = "#5F7D12"
CARD_LINE = "#C4CDDB"
SHADOW = "#D7DDE8"


# ---------------------------------------------------------------------------
# XML helpers
# ---------------------------------------------------------------------------
class Diagram:
    def __init__(self, name, width, height):
        self.name = name
        self.width = width
        self.height = height
        self.cells = []
        self._n = 0

    def _id(self, prefix):
        self._n += 1
        return "%s-%d" % (prefix, self._n)

    def vertex(self, value, style, x, y, w, h, cid=None, parent="1"):
        cid = cid or self._id("v")
        self.cells.append(
            '<mxCell id=%s value=%s style=%s vertex="1" parent=%s>'
            '<mxGeometry x="%s" y="%s" width="%s" height="%s" as="geometry"/>'
            "</mxCell>"
            % (
                quoteattr(cid), quoteattr(value), quoteattr(style), quoteattr(parent),
                _n(x), _n(y), _n(w), _n(h),
            )
        )
        return cid

    def edge(self, points, style, value="", cid=None, parent="1"):
        cid = cid or self._id("e")
        pts = list(points)
        first, last = pts[0], pts[-1]
        inner = "".join(
            '<mxPoint x="%s" y="%s"/>' % (_n(px), _n(py)) for px, py in pts[1:-1]
        )
        array = '<Array as="points">%s</Array>' % inner if inner else ""
        self.cells.append(
            '<mxCell id=%s value=%s style=%s edge="1" parent=%s>'
            '<mxGeometry relative="1" as="geometry">'
            '<mxPoint x="%s" y="%s" as="sourcePoint"/>'
            '<mxPoint x="%s" y="%s" as="targetPoint"/>%s'
            "</mxGeometry></mxCell>"
            % (
                quoteattr(cid), quoteattr(value), quoteattr(style), quoteattr(parent),
                _n(first[0]), _n(first[1]), _n(last[0]), _n(last[1]), array,
            )
        )
        return cid

    def xml(self):
        return (
            '<mxfile host="app.diagrams.net" type="device">'
            '<diagram id=%s name=%s>'
            '<mxGraphModel dx="1400" dy="900" grid="0" gridSize="10" guides="1" '
            'tooltips="1" connect="1" arrows="1" fold="1" page="1" pageScale="1" '
            'pageWidth="%s" pageHeight="%s" math="0" shadow="0">'
            "<root>"
            '<mxCell id="0"/>'
            '<mxCell id="1" parent="0"/>%s'
            "</root></mxGraphModel></diagram></mxfile>"
            % (
                quoteattr(self.name.lower().replace(" ", "-")),
                quoteattr(self.name),
                _n(self.width), _n(self.height), "".join(self.cells),
            )
        )


def _n(value):
    number = round(float(value), 2)
    if number == int(number):
        return str(int(number))
    return ("%.2f" % number).rstrip("0").rstrip(".")


def text_style(size, color=INK, bold=False, align="left", family="Helvetica",
               valign="middle", spacing=0, opacity=100, background=None):
    style = (
        "text;html=1;strokeColor=none;fillColor=%s;align=%s;verticalAlign=%s;"
        "whiteSpace=wrap;rounded=0;fontSize=%s;fontColor=%s;fontFamily=%s;"
        "spacing=0;spacingLeft=%s;opacity=%s;"
        % (background or "none", align, valign, _n(size), color, family, _n(spacing), opacity)
    )
    if bold:
        style += "fontStyle=1;"
    return style


def line_style(color, width=1.5, dashed=False, arrows=False, end_size=6):
    style = (
        "edgeStyle=none;rounded=0;html=1;strokeColor=%s;strokeWidth=%s;"
        "endArrow=%s;endFill=1;endSize=%s;"
        % (color, _n(width), "block" if arrows else "none", _n(end_size))
    )
    if dashed:
        style += "dashed=1;dashPattern=5 4;"
    return style


# ---------------------------------------------------------------------------
# ERD
# ---------------------------------------------------------------------------
# Matplotlib coordinate space: 16.2 x 13.4 units, y upwards.
SCALE = 130
SHIFT = -0.45          # move the tables down so the subtitle has room
CANVAS_H = 13.4
CANVAS_W = 16.2
# The matplotlib figure was 16 x 11.6, so its x/y units were not square.
# Stretching x by the same amount keeps the draw.io ERD at the old aspect
# ratio (and on one landscape page) without changing the type size.
ERD_STRETCH = 1.141

TABLES = {
    "users": {
        "x": 6.0, "top": 12.9, "w": 4.0,
        "fields": [
            ("user_id", "BIGINT", "PK"),
            ("full_name", "VARCHAR(120)", ""),
            ("email", "VARCHAR(160)", "UQ"),
            ("password_hash", "VARCHAR(100)", ""),
            ("role", "VARCHAR(20)", ""),
            ("status", "VARCHAR(20)", ""),
        ],
    },
    "organizers": {
        "x": 11.0, "top": 12.9, "w": 4.8,
        "fields": [
            ("organizer_id", "BIGINT", "PK"),
            ("user_id", "BIGINT", "FK"),
            ("organization_name", "VARCHAR(150)", ""),
            ("verification_status", "VARCHAR(20)", ""),
            ("verified_by", "BIGINT", "FK"),
        ],
    },
    "events": {
        "x": 11.0, "top": 10.2, "w": 4.8,
        "fields": [
            ("event_id", "BIGINT", "PK"),
            ("organizer_id", "BIGINT", "FK"),
            ("title", "VARCHAR(150)", ""),
            ("event_date", "DATE", ""),
            ("status", "VARCHAR(20)", ""),
        ],
    },
    "event_categories": {
        "x": 11.0, "top": 7.5, "w": 4.8,
        "fields": [
            ("category_id", "BIGINT", "PK"),
            ("event_id", "BIGINT", "FK"),
            ("name", "VARCHAR(60)", ""),
            ("distance_km", "DECIMAL(5,1)", ""),
            ("price", "DECIMAL(10,2)", ""),
            ("quota", "INT", ""),
        ],
    },
    "registrations": {
        "x": 6.0, "top": 10.2, "w": 4.2,
        "fields": [
            ("registration_id", "BIGINT", "PK"),
            ("registration_code", "VARCHAR(20)", "UQ"),
            ("user_id", "BIGINT", "FK"),
            ("category_id", "BIGINT", "FK"),
            ("bib_number", "VARCHAR(15)", ""),
            ("status", "VARCHAR(20)", ""),
            ("total_amount", "DECIMAL(10,2)", ""),
        ],
    },
    "payments": {
        "x": 6.0, "top": 7.0, "w": 4.2,
        "fields": [
            ("payment_id", "BIGINT", "PK"),
            ("registration_id", "BIGINT", "FK"),
            ("reference_no", "VARCHAR(40)", "UQ"),
            ("method", "VARCHAR(20)", ""),
            ("amount", "DECIMAL(10,2)", ""),
            ("status", "VARCHAR(20)", ""),
        ],
    },
    "results": {
        "x": 6.0, "top": 3.8, "w": 4.2,
        "fields": [
            ("result_id", "BIGINT", "PK"),
            ("registration_id", "BIGINT", "FK"),
            ("finish_time_seconds", "INT", ""),
            ("overall_position", "INT", ""),
            ("category_position", "INT", ""),
        ],
    },
    "announcements": {
        "x": 11.0, "top": 3.8, "w": 4.8,
        "fields": [
            ("announcement_id", "BIGINT", "PK"),
            ("event_id", "BIGINT", "FK"),
            ("created_by", "BIGINT", "FK"),
            ("title", "VARCHAR(150)", ""),
            ("audience", "VARCHAR(20)", ""),
        ],
    },
    "audit_logs": {
        "x": 0.2, "top": 8.6, "w": 4.8,
        "fields": [
            ("log_id", "BIGINT", "PK"),
            ("user_id", "BIGINT", "FK"),
            ("action", "VARCHAR(30)", ""),
            ("entity_type", "VARCHAR(40)", ""),
            ("entity_id", "VARCHAR(40)", ""),
            ("ip_address", "VARCHAR(45)", ""),
        ],
    },
}


def build_erd():
    d = Diagram("RunEase ERD", CANVAS_W * SCALE * ERD_STRETCH, CANVAS_H * SCALE)

    def X(v):
        return v * SCALE * ERD_STRETCH

    def Y(v):
        """Matplotlib y (shifted tables/edges) to draw.io y."""
        return (CANVAS_H - (v + SHIFT)) * SCALE

    def YT(v):
        """Unshifted y for titles and the legend."""
        return (CANVAS_H - v) * SCALE

    d.vertex(
        "RunEase — Entity Relationship Diagram",
        text_style(34, NAVY, bold=True, valign="top"),
        X(0.2), YT(13.2), X(14.5), 48,
    )
    d.vertex(
        "Nine tables in third normal form. Solid lines are primary relationships; "
        "dashed lines are secondary actor references.",
        text_style(16, SLATE, valign="top"),
        X(0.2), YT(12.94), X(15.0), 30,
    )

    boxes = {}
    header_h = 49.4
    row_h = 26.65
    for name, spec in TABLES.items():
        x_u, top_u, w_u = spec["x"], spec["top"], spec["w"]
        h_u = 0.38 + 0.205 * len(spec["fields"]) + 0.06
        x, top, w, h = X(x_u), Y(top_u), X(w_u), h_u * SCALE
        boxes[name] = {
            "x": x_u, "y": top_u, "w": w_u, "h": h_u,
            "top": top_u, "bottom": top_u + h_u,
            "left": x_u, "right": x_u + w_u,
        }

        d.vertex(
            "",
            "rounded=1;arcSize=4;whiteSpace=wrap;html=1;fillColor=%s;"
            "strokeColor=%s;strokeWidth=1;shadow=1;shadowColor=%s;shadowOpacity=55;"
            % (WHITE, CARD_LINE, SHADOW),
            x, top, w, h,
            cid="%s-card" % name,
        )
        d.vertex(
            name,
            "rounded=1;arcSize=12;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=none;"
            "fontColor=%s;fontSize=16;fontStyle=1;align=left;spacingLeft=14;"
            "verticalAlign=middle;" % (NAVY, LIME),
            x + 2, top + 2, w - 4, header_h - 3,
            cid="%s-header" % name,
        )
        for i, (field, ftype, key) in enumerate(spec["fields"]):
            ry = top + header_h + i * row_h
            d.vertex(
                "",
                "rounded=0;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=none;"
                % (PAPER if i % 2 == 0 else WHITE),
                x + 2, ry, w - 4, row_h,
            )
            if key:
                d.vertex(
                    key,
                    text_style(8.5, AMBER if key == "PK" else BLUE, bold=True),
                    x + 10, ry, 32, row_h,
                )
            d.vertex(
                field,
                text_style(11.5, INK, family="Courier New"),
                x + 46, ry, w - 46 - 96, row_h,
            )
            d.vertex(
                ftype,
                text_style(9.5, SLATE, align="right", family="Courier New"),
                x + w - 100, ry, 92, row_h,
            )

    def box(name, anchor):
        b = boxes[name]
        if anchor == "left":
            return (b["left"], b["y"] + b["h"] / 2)
        if anchor == "right":
            return (b["right"], b["y"] + b["h"] / 2)
        if anchor == "top":
            return (b["x"] + b["w"] / 2, b["top"])
        if anchor == "bottom":
            return (b["x"] + b["w"] / 2, b["bottom"])
        raise ValueError(anchor)

    def P(v):
        return (X(v[0]), Y(v[1]))

    def add_edge(points, label=None, lx=None, ly=None, color=INK, dashed=False,
                 lcolor=None, lsize=11):
        pts = [P(p) for p in points]
        d.edge(pts, line_style(color, 1.5, dashed, arrows=True))
        if label:
            w = max(58, len(label) * 7.2 + 16)
            d.vertex(
                label,
                text_style(lsize, lcolor or color, align="center", background=WHITE),
                X(lx) - w / 2, Y(ly) - 11, w, 22,
            )

    u, o, e, c = (boxes[k] for k in ("users", "organizers", "events", "event_categories"))
    r, p, rs = (boxes[k] for k in ("registrations", "payments", "results"))
    a, au = boxes["announcements"], boxes["audit_logs"]

    add_edge([(u["right"], 12.25), (o["x"], 12.25)], "1 : N", 10.5, 12.42)
    add_edge([(o["x"] + o["w"] / 2, o["bottom"]), (e["x"] + e["w"] / 2, e["top"])],
             "1 : N", 13.55, 11.78)
    add_edge([(e["x"] + e["w"] / 2, e["bottom"]), (c["x"] + c["w"] / 2, c["top"])],
             "1 : N", 13.55, 8.98)

    add_edge([(u["x"] + u["w"] / 2, u["bottom"]), (r["x"] + r["w"] / 2, r["top"])],
             "1 : N", 8.33, 10.72)
    add_edge([(r["x"] + r["w"] / 2, r["bottom"]), (p["x"] + p["w"] / 2, p["top"])],
             "1 : 1", 8.33, 7.67)
    add_edge([(r["x"], 9.2), (5.55, 9.2), (5.55, 3.05), (rs["x"], 3.05)],
             "1 : 0..1", 5.55, 6.1, lsize=10)
    add_edge([(r["right"], 8.85), (c["x"], 7.15)], "N : 1", 10.62, 8.05)
    add_edge([(e["right"], 9.5), (16.05, 9.5), (16.05, 3.05), (a["right"], 3.05)],
             "1 : N", 16.05, 6.2)
    add_edge([(u["x"], 12.2), (au["right"], au["top"])], "actor", 4.98, 10.5,
             dashed=True, lsize=10)
    add_edge([(u["x"], 11.6), (0.0, 11.6), (0.0, 2.6), (rs["x"], 2.6)],
             "recorded_by", 0.75, 5.9, dashed=True, lsize=10)
    add_edge([(o["x"], 12.6), (u["right"], 12.6)], dashed=True)

    d.vertex(
        "PK  primary key     FK  foreign key     UQ  unique constraint     "
        "1 : N  one-to-many     1 : 1  one-to-one     N : 1  many-to-one",
        text_style(11, SLATE, valign="top"),
        X(0.2), YT(0.75), X(15.6), 24,
    )

    return d


# ---------------------------------------------------------------------------
# Application flow (swimlane flowchart)
# ---------------------------------------------------------------------------
FS = 100
FW = 24.0
FH = 15.2


def build_flow():
    d = Diagram("RunEase Flow", FW * FS, FH * FS)

    def X(v):
        return v * FS

    def Y(v):
        return (FH - v) * FS

    d.vertex(
        "RunEase — Flow of Application",
        text_style(30, NAVY, bold=True, valign="top"),
        X(0.35), Y(15.05), X(15.0), 36,
    )
    d.vertex(
        "Public browsing, authentication, role-based workspaces, approval workflow "
        "and participant lifecycle.",
        text_style(14, SLATE, valign="top"),
        X(0.35), Y(14.74), X(18.0), 26,
    )

    lanes = [
        ("Visitor / Auth", 13.35, 15.0, "#EEF2F7", SLATE),
        ("Participant", 9.35, 13.35, "#EAF1FF", BLUE),
        ("Organizer", 5.35, 9.35, "#F0F8DB", GREEN),
        ("Administrator", 1.15, 5.35, "#FDF3E2", AMBER),
    ]
    for name, bottom, top, fill, accent in lanes:
        d.vertex(
            "",
            "rounded=0;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=none;" % fill,
            X(2.55), Y(top), X(21.1), (top - bottom) * FS,
        )
        # white separator on top of each lane
        d.edge([(X(2.55), Y(top)), (X(23.65), Y(top))], line_style(WHITE, 3))
        # coloured accent on the left of each lane
        d.edge([(X(2.55), Y(bottom)), (X(2.55), Y(top))], line_style(accent, 3))
        cy = (bottom + top) / 2
        d.vertex(
            name,
            text_style(16, accent, bold=True, align="center"),
            X(0.35) - 45, Y(cy) - 100, 90, 200,
            # rotate around the cell centre
        )
        # draw.io applies rotation to the style; patch the last cell
        d.cells[-1] = d.cells[-1].replace('style="', 'style="rotation=-90;', 1)

    nodes = {}

    def box(key, x, y, text, lane_color=NAVY, w=2.75, h=0.72, fill=WHITE,
            fontsize=12, bold=False):
        nodes[key] = {"x": x, "y": y, "w": w, "h": h,
                      "left": x - w / 2, "right": x + w / 2,
                      "top": y + h / 2, "bottom": y - h / 2}
        style = (
            "rounded=1;arcSize=18;whiteSpace=wrap;html=1;fillColor=%s;"
            "strokeColor=%s;strokeWidth=1.5;fontSize=%s;fontColor=%s;"
            % (fill, lane_color, _n(fontsize), INK)
        )
        if bold:
            style += "fontStyle=1;"
        d.vertex(text, style, X(x - w / 2), Y(y + h / 2), X(w), Y(y - h / 2) - Y(y + h / 2),
                 cid="node-%s" % key)

    def terminal(key, x, y, text, color=NAVY):
        nodes[key] = {"x": x, "y": y, "w": 2.2, "h": 0.72,
                      "left": x - 1.1, "right": x + 1.1,
                      "top": y + 0.36, "bottom": y - 0.36}
        d.vertex(
            text,
            "rounded=1;arcSize=50;whiteSpace=wrap;html=1;fillColor=%s;strokeColor=%s;"
            "strokeWidth=1.5;fontSize=12;fontColor=%s;fontStyle=1;"
            % (NAVY, color, LIME),
            X(x - 1.1), Y(y + 0.36), X(2.2), 72,
            cid="node-%s" % key,
        )

    def diamond(key, x, y, text, color=AMBER, w=2.9, h=1.15, fontsize=11):
        nodes[key] = {"x": x, "y": y, "w": w, "h": h,
                      "left": x - w / 2, "right": x + w / 2,
                      "top": y + h / 2, "bottom": y - h / 2}
        d.vertex(
            text,
            "rhombus;whiteSpace=wrap;html=1;fillColor=#FFF8EA;strokeColor=%s;"
            "strokeWidth=1.5;fontSize=%s;fontColor=%s;" % (color, _n(fontsize), INK),
            X(x - w / 2), Y(y + h / 2), X(w), Y(y - h / 2) - Y(y + h / 2),
            cid="node-%s" % key,
        )

    def arrow(a, b, points=None, color=SLATE, dashed=False, label=None,
              lx=None, ly=None, lsize=10, ha="center"):
        if points is None:
            points = [(nodes[a]["x"], nodes[a]["y"]), (nodes[b]["x"], nodes[b]["y"])]
        pts = [(X(px), Y(py)) for px, py in points]
        d.edge(pts, line_style(color, 1.7, dashed, arrows=True))
        if label:
            w = max(70, len(label) * 6.4 + 16)
            d.vertex(
                label,
                text_style(lsize, color, align=ha, background=WHITE),
                X(lx) - (w / 2 if ha == "center" else 0), Y(ly) - 10, w, 20,
            )

    # Visitor / auth lane
    terminal("start", 4.4, 14.15, "Start")
    box("catalogue", 7.85, 14.15, "Public catalogue\nfilter · search · sort")
    box("auth", 11.35, 14.15, "Sign in or\ncreate account")
    diamond("valid", 14.9, 14.15, "Credentials\nvalid?")
    box("session", 18.6, 14.15, "Session created\n+ role guard", lane_color=NAVY, bold=True)

    # Participant lane
    box("p_dash", 4.4, 12.3, "Participant\ndashboard", BLUE)
    box("p_browse", 7.85, 12.3, "Browse approved\nevents", BLUE)
    box("p_detail", 11.35, 12.3, "Event detail +\nrace categories", BLUE)
    box("p_checkout", 14.9, 12.3, "Checkout form\n(client + server validation)", BLUE,
        fontsize=10.5)
    box("p_pay", 18.6, 12.3, "Pay now or\nreserve entry", BLUE)
    box("p_confirmed", 18.6, 10.35, "Entry confirmed\nbib issued", BLUE, fill=MINT)
    box("p_manage", 14.9, 10.35, "Manage entry\npay · cancel", BLUE)
    box("p_error", 7.85, 10.35, "Cancelled entry\n+ refund status", BLUE, fill="#FFF1F1")
    terminal("p_end", 4.4, 10.35, "End")

    # Organizer lane
    box("o_dash", 4.4, 8.3, "Organizer\ndashboard", GREEN)
    box("o_create", 7.85, 8.3, "Create event\n(DRAFT)", GREEN)
    box("o_cat", 11.35, 8.3, "Add race\ncategories", GREEN)
    box("o_submit", 14.9, 8.3, "Submit for\napproval (PENDING)", GREEN, fontsize=10.5)
    box("o_manage", 18.6, 6.25, "Manage\nparticipants", GREEN)
    box("o_checkin", 14.9, 6.25, "Race-day\ncheck-in", GREEN)
    box("o_results", 11.35, 6.25, "Record\nfinish times", GREEN)
    box("o_reports", 7.85, 6.25, "Reports, export\n+ announcements", GREEN, fill=MINT,
        fontsize=10.5)
    terminal("o_end", 4.4, 6.25, "End")

    # Administrator lane
    box("a_dash", 4.4, 4.3, "Admin\ndashboard", AMBER)
    box("a_orgs", 7.85, 4.3, "Verify\norganizers", AMBER)
    box("a_queue", 11.35, 4.3, "Review event\nqueue", AMBER)
    diamond("a_decision", 14.9, 4.3, "Approve or\nreject?")
    box("a_users", 11.35, 2.25, "Manage user\naccounts", AMBER)
    box("a_audit", 7.85, 2.25, "Audit trail\n+ reports", AMBER, fill=MINT)
    terminal("a_end", 4.4, 2.25, "End")

    # Main horizontal flows
    arrow("start", "catalogue", [(nodes["start"]["right"], 14.15), (nodes["catalogue"]["left"], 14.15)])
    arrow("catalogue", "auth", [(nodes["catalogue"]["right"], 14.15), (nodes["auth"]["left"], 14.15)])
    arrow("auth", "valid", [(nodes["auth"]["right"], 14.15), (nodes["valid"]["left"], 14.15)])
    arrow("valid", "session", [(nodes["valid"]["right"], 14.15), (nodes["session"]["left"], 14.15)],
          label="yes", lx=16.95, ly=14.32, lsize=10)

    arrow("p_dash", "p_browse", [(nodes["p_dash"]["right"], 12.3), (nodes["p_browse"]["left"], 12.3)])
    arrow("p_browse", "p_detail", [(nodes["p_browse"]["right"], 12.3), (nodes["p_detail"]["left"], 12.3)])
    arrow("p_detail", "p_checkout", [(nodes["p_detail"]["right"], 12.3), (nodes["p_checkout"]["left"], 12.3)])
    arrow("p_checkout", "p_pay", [(nodes["p_checkout"]["right"], 12.3), (nodes["p_pay"]["left"], 12.3)])
    arrow("p_pay", "p_confirmed", [(18.6, nodes["p_pay"]["bottom"]), (18.6, nodes["p_confirmed"]["top"])])
    arrow("p_confirmed", "p_manage", [(nodes["p_confirmed"]["left"], 10.35), (nodes["p_manage"]["right"], 10.35)])
    arrow("p_manage", "p_error", [(nodes["p_manage"]["left"], 10.35), (nodes["p_error"]["right"], 10.35)],
          label="cancel", lx=11.42, ly=10.55, lsize=10)
    arrow("p_error", "p_end", [(nodes["p_error"]["left"], 10.35), (nodes["p_end"]["right"], 10.35)])

    arrow("o_dash", "o_create", [(nodes["o_dash"]["right"], 8.3), (nodes["o_create"]["left"], 8.3)])
    arrow("o_create", "o_cat", [(nodes["o_create"]["right"], 8.3), (nodes["o_cat"]["left"], 8.3)])
    arrow("o_cat", "o_submit", [(nodes["o_cat"]["right"], 8.3), (nodes["o_submit"]["left"], 8.3)])
    arrow("o_submit", "o_manage",
          [(14.9, nodes["o_submit"]["bottom"]), (14.9, 7.35), (18.6, 7.35), (18.6, nodes["o_manage"]["top"])])
    arrow("o_manage", "o_checkin", [(nodes["o_manage"]["left"], 6.25), (nodes["o_checkin"]["right"], 6.25)])
    arrow("o_checkin", "o_results", [(nodes["o_checkin"]["left"], 6.25), (nodes["o_results"]["right"], 6.25)])
    arrow("o_results", "o_reports", [(nodes["o_results"]["left"], 6.25), (nodes["o_reports"]["right"], 6.25)])
    arrow("o_reports", "o_end", [(nodes["o_reports"]["left"], 6.25), (nodes["o_end"]["right"], 6.25)])

    arrow("a_dash", "a_orgs", [(nodes["a_dash"]["right"], 4.3), (nodes["a_orgs"]["left"], 4.3)])
    arrow("a_orgs", "a_queue", [(nodes["a_orgs"]["right"], 4.3), (nodes["a_queue"]["left"], 4.3)])
    arrow("a_queue", "a_decision", [(nodes["a_queue"]["right"], 4.3), (nodes["a_decision"]["left"], 4.3)])
    arrow("a_decision", "a_users",
          [(14.9, nodes["a_decision"]["bottom"]), (14.9, 3.25), (11.35, 3.25), (11.35, nodes["a_users"]["top"])])
    arrow("a_users", "a_audit", [(nodes["a_users"]["left"], 2.25), (nodes["a_audit"]["right"], 2.25)])
    arrow("a_audit", "a_end", [(nodes["a_audit"]["left"], 2.25), (nodes["a_end"]["right"], 2.25)])

    # Role bus from session
    bus_x = 2.95
    d.edge(
        [(X(nodes["session"]["x"]), Y(nodes["session"]["top"])),
         (X(nodes["session"]["x"]), Y(15.05)),
         (X(bus_x), Y(15.05)),
         (X(bus_x), Y(nodes["a_dash"]["y"]))],
        line_style(NAVY, 1.7),
    )
    for key, color in (("p_dash", BLUE), ("o_dash", GREEN), ("a_dash", AMBER)):
        d.edge(
            [(X(bus_x), Y(nodes[key]["y"])), (X(nodes[key]["left"]), Y(nodes[key]["y"]))],
            line_style(color, 1.7, arrows=True),
        )
    d.vertex(
        "role-based redirect",
        text_style(10, NAVY, align="center"),
        X(3.35) - 40, Y(13.55) - 80, 80, 160,
    )
    d.cells[-1] = d.cells[-1].replace('style="', 'style="rotation=-90;', 1)

    # Cross-role handoffs
    arrow("o_submit", "a_queue",
          [(14.9, nodes["o_submit"]["bottom"]), (14.9, 7.35), (9.85, 7.35),
           (9.85, 4.75), (nodes["a_queue"]["left"], 4.75)],
          color=AMBER, dashed=True, label="1  approval request",
          lx=12.35, ly=7.62, lsize=10)
    arrow("a_decision", "o_manage",
          [(nodes["a_decision"]["right"], 4.3), (20.35, 4.3), (20.35, 5.55),
           (18.6, 5.55), (18.6, nodes["o_manage"]["bottom"])],
          color=GREEN, dashed=True, label="2  approved & published",
          lx=20.35, ly=4.98, lsize=10)
    arrow("a_decision", "o_create",
          [(nodes["a_decision"]["bottom"], 3.85), (15.9, 3.85), (15.9, 1.75),
           (6.35, 1.75), (6.35, 7.4), (7.55, 7.4), (7.55, nodes["o_create"]["bottom"])],
          color=RED, dashed=True, label="3  rejected with reason",
          lx=10.6, ly=2.02, lsize=10)
    arrow("p_confirmed", "o_manage",
          [(18.6, nodes["p_confirmed"]["bottom"]), (18.6, nodes["o_manage"]["top"])],
          color=BLUE, dashed=True, label="4  new registration",
          lx=18.6, ly=9.02, lsize=10)

    # Visitor invalid login loop
    arrow("valid", "auth",
          [(14.9, nodes["valid"]["top"]), (14.9, 14.95), (11.35, 14.95), (11.35, nodes["auth"]["top"])],
          color=RED, dashed=True, label="no · error message",
          lx=13.1, ly=14.95, lsize=10)

    # Legend
    d.edge([(X(0.35), Y(0.72)), (X(1.05), Y(0.72))], line_style(SLATE, 2))
    d.vertex("main flow", text_style(11, SLATE), X(1.2), Y(0.83), X(1.4), 22)
    d.edge([(X(0.35), Y(0.4)), (X(1.05), Y(0.4))], line_style(AMBER, 2, dashed=True))
    d.vertex("cross-role handoff", text_style(11, SLATE), X(1.2), Y(0.51), X(2.3), 22)
    d.vertex(
        "Validation happens twice: browser constraints and server-side checks. "
        "Authentication, role checks and CSRF protect every state-changing action.",
        text_style(11, SLATE), X(6.5), Y(0.66), X(13.0), 22,
    )

    return d


def main():
    erd = build_erd()
    flow = build_flow()
    erd_path = OUT / "erd.drawio"
    flow_path = OUT / "flowchart.drawio"
    erd_path.write_text(erd.xml(), encoding="utf-8")
    flow_path.write_text(flow.xml(), encoding="utf-8")
    print("Wrote", erd_path)
    print("Wrote", flow_path)


if __name__ == "__main__":
    main()
