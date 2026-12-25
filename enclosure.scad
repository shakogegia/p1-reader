// Enclosure for the P1 reader: a Wemos D1 mini without header pins, with a flat
// RJ12 cable from the smart meter's P1 port soldered straight to it.
// Units: mm. Coordinates: x runs along the board (x = 0 is the inside face of
// the USB end wall), y across it, z up (z = 0 is the inside of the floor).
//
// Two parts, both print without supports on the Bambu A1:
//   base  open box, prints standing on its floor
//   lid   prints upside down, its top face on the bed
//
// How the board is held, without screws or glue so it lifts out again:
//   - the micro-USB end: the USB socket (under the board on the D1 mini) rests
//     on a shelf and sits in a pocket in the end wall, and a block on the lid
//     presses the board down
//   - the antenna end: the two corners rest on posts with a lip beyond the
//     board's edge, and two pins on the lid press the corners down
// The cable comes in low through the far end wall, lies on a block and is
// held with a small cable tie through the block's tunnel.

/* [View] */
part = "assembly"; // [assembly, exploded, cutaway, base, lid, fit, none]
explode = 28;

/* [D1 mini: AZDelivery D1 Mini, standard D1 mini sizes, generous clearances] */
pcb_l = 34.2;       // board length, USB edge to antenna edge
pcb_w = 25.6;       // board width
pcb_t = 1.0;        // board thickness
usb_bottom = true;  // micro-USB socket under the board (D1 mini), not on top
usb_w = 7.5;        // micro-USB socket width
usb_h = 2.6;        // micro-USB socket height off the board
usb_over = 0.8;     // how far the socket sticks out past the board edge
usb_dy = 0;         // socket offset from the board's centre line (+ = toward the 3V3 side)
pin0 = 3.0;         // first pin hole from the USB edge (only used for the stand-in)

/* [Room for the wiring] */
below = 12;         // board underside to floor: the cable (its top is at 7) + room to bend the wires and for the resistor
above = 7;          // board top to the underside of the lid

/* [Cable: sized loose; the cable tie holds it] */
cable_w = 7.2;      // flat RJ12 cable width (typical 6-6.6)
cable_t = 3.0;      // flat RJ12 cable thickness (typical 2-2.6)
tie_w = 2.8;        // cable tie width (plus a little)
tie_h = 1.6;        // cable tie thickness (plus a little)
anchor_h = 4;       // height of the block the cable lies on
anchor_l = 5;       // block length along the cable

/* [Box] */
wall = 2.0;
floor_t = 1.6;
lid_t = 1.6;
r_out = 3;          // outer corner radius
gap = 0.3;          // USB end wall to board edge
clear = 0.8;        // board side to side wall, each side (room for the reset button)
post_l = 4;         // how far the antenna-end posts reach under the board
post_w = 4.6;       // post width from the side wall
post_lip = 1.5;     // lip beyond the board's antenna edge
post_clear = 0.5;   // board edge to lip
cable_zone = 7;     // room between the posts and the far wall for the cable
lip_h = 4;          // lid skirt depth
lip_t = 1.6;        // lid skirt thickness
snap_l = 16;        // length of each snap ridge on the lid's skirt
snap_d = 0.6;       // how far a ridge sticks out from the skirt
snap_h = 1.4;       // ridge height at the skirt; it tapers to 0.4 at the tip
lip_clear = 0.15;   // skirt to wall
plug_w = 11.5;      // window for the USB plug's moulding
plug_h = 8;
pocket_clear = 0.25; // around the USB socket in its pocket

$fn = 40;

// Derived
x1 = gap + pcb_l;                                   // board's antenna edge
X = x1 + post_clear + post_lip + cable_zone;        // inside length
Y = pcb_w + 2 * clear;                              // inside width
zb = below;                                         // board underside
zt = zb + pcb_t;                                    // board top
H = zt + above;                                     // inside height
usb_y = Y / 2 + usb_dy;
usb_z = usb_bottom ? zb - usb_h / 2 : zt + usb_h / 2;
pocket_d = max(usb_over - gap + 0.2, 0.6);          // pocket depth into the end wall
cable_z = anchor_h + cable_t / 2;
r_in = max(r_out - wall, 0.5);

module rbox(s, r) {  // box with rounded vertical edges, corner at the origin
    hull() for (i = [r, s.x - r], j = [r, s.y - r]) translate([i, j, 0]) cylinder(r = r, h = s.z);
}

module xslot(w, h, r, x0, x1, yc, zc) {  // rounded window through a wall along x
    rr = min(r, w / 2, h / 2);
    hull() for (j = [-1, 1], k = [-1, 1])
        translate([x0, yc + j * (w / 2 - rr), zc + k * (h / 2 - rr)]) rotate([0, 90, 0]) cylinder(r = rr, h = x1 - x0);
}

// ---------------------------------------------------------------- base

module shell() {
    difference() {
        translate([-wall, -wall, -floor_t]) rbox([X + 2 * wall, Y + 2 * wall, floor_t + H], r_out);
        rbox([X, Y, H + 1], r_in);
    }
}

module supports() {
    // USB end, socket on top: a rib under the middle of the board edge,
    // between the socket's solder tabs. With the socket underneath, its pocket
    // and its shelf hold that end instead.
    if (!usb_bottom) translate([0, usb_y - 1.5, 0]) cube([gap + 2.2, 3, zb]);
    // socket underneath: a shelf on the end wall that the socket rests on
    if (usb_bottom) translate([0, usb_y - usb_w / 2 + 0.8, 0]) cube([gap + 3, usb_w - 1.6, zb - usb_h]);
    // antenna end: corner posts with a lip beyond the board edge
    for (y0 = [0, Y - post_w]) translate([0, y0, 0]) {
        translate([x1 - post_l, 0, 0]) cube([post_l + post_clear + post_lip, post_w, zb]);
        translate([x1 + post_clear, 0, 0]) cube([post_lip, post_w, zt + 1.5]);
    }
}

module anchor() {
    w = cable_w + 3;
    difference() {
        translate([X - anchor_l, Y / 2 - w / 2, 0]) cube([anchor_l, w, anchor_h]);
        // tunnel for the cable tie, along y at floor level
        translate([X - anchor_l / 2 - tie_w / 2, Y / 2 - w / 2 - 1, -0.01]) cube([tie_w, w + 2, tie_h]);
    }
}

module base_cuts() {
    // USB: a snug pocket for the socket in the inner part of the wall, and a
    // bigger window from outside for the plug's moulding
    translate([-pocket_d, usb_y - (usb_w + 2 * pocket_clear) / 2, usb_z - (usb_h + 2 * pocket_clear) / 2])
        cube([pocket_d + 0.01, usb_w + 2 * pocket_clear, usb_h + 2 * pocket_clear]);
    xslot(plug_w, plug_h, 1.5, -wall - 1, -pocket_d + 0.01, usb_y, usb_z);
    // cable hole, low in the far wall, level with the top of the anchor block
    xslot(cable_w + 0.6, cable_t + 0.6, 1, X - 0.01, X + wall + 1, Y / 2, cable_z);
    // detent grooves for the lid's ridges, on both long walls
    gd = snap_d - lip_clear + 0.15;  // groove depth into the wall
    for (y = [-gd, Y]) translate([X / 2 - snap_l / 2 - 1, y, H - lip_h / 2 - snap_h / 2 - 0.2])
        cube([snap_l + 2, gd + 0.01, snap_h + 0.4]);
}

module base() {
    difference() {
        union() { shell(); supports(); anchor(); }
        base_cuts();
    }
}

// ---------------------------------------------------------------- lid

module lid() {
    s0 = lip_clear;
    s1 = lip_clear + lip_t;
    translate([-wall, -wall, H]) rbox([X + 2 * wall, Y + 2 * wall, lid_t], r_out);
    // skirt that fits inside the walls
    difference() {
        translate([s0, s0, H - lip_h]) rbox([X - 2 * s0, Y - 2 * s0, lip_h + 0.01], max(r_in - s0, 0.5));
        translate([s1, s1, H - lip_h - 1]) rbox([X - 2 * s1, Y - 2 * s1, lip_h + 2], 0.5);
    }
    // ridges that click into the grooves
    // (a tapered profile: a lead-in on both sides, and it prints without support)
    for (side = [0, 1]) translate([X / 2 - snap_l / 2, side ? Y - s0 : s0, H - lip_h / 2])
        mirror([0, side ? 0 : 1, 0]) hull() {
            translate([0, -0.01, -snap_h / 2]) cube([snap_l, 0.01, snap_h]);
            translate([0, snap_d - 0.01, -0.2]) cube([snap_l, 0.01, 0.4]);
        }
    // presses the USB end down: on the board, or on the socket if it's on top
    pz = usb_bottom ? zt : zt + usb_h;
    translate([s1 - 0.01, usb_y - 2.5, pz]) cube([4.5 - s1, 5, H - pz + 0.01]);
    // press the antenna-end corners down onto the posts
    for (y0 = [clear + 0.8, Y - clear - 0.8 - 3]) translate([x1 - 3.5, y0, zt]) cube([3, 3, H - zt + 0.01]);
}

// ---------------------------------------------------------------- stand-ins (not printed)

bx = gap;     // board corner
by = clear;
rows = [1.37, pcb_w - 1.37];            // pin rows: right-hand (5V side), left-hand (3V3 side)
function pin(row, i) = [bx + pin0 + i * 2.54, by + rows[row], 0];
SOLDERED = [[0, 0], [0, 1], [0, 6], [1, 0]];  // 5V, G, RX, 3V3
WIRES = ["#c0392b", "#222222", "#e0b020"];    // 5V, G, RX; only the resistor goes to 3V3

module path(pts, r) {  // a round wire through the points
    for (i = [0:len(pts) - 2]) hull() for (p = [pts[i], pts[i + 1]]) translate(p) sphere(r = r, $fn = 16);
}

module pcb_standin() {
    difference() {
        translate([bx, by, zb]) cube([pcb_l, pcb_w, pcb_t]);
        for (r = [0, 1], i = [0:7]) translate(pin(r, i)) translate([0, 0, zb - 1]) cylinder(d = 1, h = pcb_t + 2, $fn = 24);
    }
}
module esp_standin() {
    translate([bx + pcb_l - 24, by + (pcb_w - 16) / 2, zt]) cube([24, 16, 0.8]);
    translate([bx + pcb_l - 23, by + (pcb_w - 12) / 2, zt + 0.8]) cube([15, 12, 2.2]);
}
module usb_standin() {
    translate([bx - usb_over, usb_y - usb_w / 2, usb_bottom ? zb - usb_h : zt]) cube([5.5, usb_w, usb_h]);
    translate([bx + 10, by + pcb_w / 2 - 3, zb - 1.7]) cube([10, 6, 1.7]);  // CH340 under the board
}
module pads_standin() {  // the plated pin holes
    for (r = [0, 1], i = [0:7]) translate(pin(r, i)) translate([0, 0, zb - 0.05]) difference() {
        cylinder(d = 1.7, h = pcb_t + 0.1, $fn = 24);
        translate([0, 0, -1]) cylinder(d = 1, h = pcb_t + 2, $fn = 24);
    }
}
module joints_standin() {  // solder on top of the board
    for (s = SOLDERED) translate(pin(s[0], s[1])) translate([0, 0, zt]) cylinder(d1 = 1.7, d2 = 0.7, h = 1.1, $fn = 24);
}
module wire_standin(k) {  // from the cable's cut end up into its hole from below
    p = pin(SOLDERED[k][0], SOLDERED[k][1]);
    from = [x1 - 8, Y / 2 + (k - 1) * 1.6, cable_z];
    path([from, from + [-1.5, 0, 0], [p.x + 1.5, p.y + 0.8, cable_z + 0.5], [p.x, p.y, cable_z + 2], [p.x, p.y, zb + 0.5]], 0.5);
}
// the resistor, under the board from RX to 3V3
res_a = pin(0, 6) + [0, 0, zb - 4];
res_b = pin(1, 0) + [0, 0, zb - 4];
module resistor_standin() {
    d = (res_b - res_a) / norm(res_b - res_a);
    m = (res_a + res_b) / 2;
    path([m - d * 2.4, m + d * 2.4], 1.2);
}
module resistor_legs_standin() {  // in their insulating sleeves
    path([res_a + [0, 0, 4.5], res_a, res_b, res_b + [0, 0, 4.5]], 0.45);
}
module cable_standin() {
    translate([x1 - 8, Y / 2 - cable_w / 2, anchor_h]) cube([X + wall + 22 - (x1 - 8), cable_w, cable_t]);
}
module board_standin() {
    color("#1f4e8c") pcb_standin();
    color("#b9bcc0") esp_standin();
    color("#b9bcc0") usb_standin();
    color("#c8a648") pads_standin();
    color("#c4c7ca") joints_standin();
    for (k = [0:2]) color(WIRES[k]) wire_standin(k);
    color("#d8b98a") resistor_standin();
    color("#e07a20") resistor_legs_standin();
}

// ---------------------------------------------------------------- parts

module assembly(e = 0) {
    color("#d9d6cf") base();
    color("#d9d6cf") translate([0, 0, 1.6 * e]) lid();
    translate([0, 0, 0.8 * e]) board_standin();
    color("#202020") cable_standin();
}

if (part == "assembly") assembly();
else if (part == "exploded") assembly(explode);
else if (part == "cutaway") difference() {
    assembly();
    translate([-50, Y / 2 + 3, -50]) cube([200, 100, 200]);
}
else if (part == "base") translate([0, 0, floor_t]) base();
else if (part == "lid") rotate([180, 0, 0]) translate([0, 0, -(H + lid_t)]) lid();
else if (part == "fit") translate([0, 0, floor_t]) intersection() {  // the USB end, for a quick fit test
    base();
    translate([-10, -10, -10]) cube([10 + 9, Y + 20, H + 20]);
}
