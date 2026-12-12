/*
 * auxo-tui — the Auxo GNU/Linux text installer (C + ncurses).
 *
 * It runs on the bare Linux console of the live ISO (no desktop needed). It only asks the
 * questions: what the machine has comes from `auxo-installer --probe`, and the answers go to the
 * proven install engine as a JSON file (`auxo-installer --config FILE --no-tui --progress`),
 * whose @@ progress lines drive the install screen.
 *
 *   auxo-tui [--dry-run]
 *
 * Environment (for tests): AUXO_ENGINE (the engine), AUXO_TUI_LOG (keys + screens),
 * AUXO_TUI_CONFIG (where the answers go; default /tmp/auxo-install.json).
 */
#define _GNU_SOURCE
#include <ctype.h>
#include <errno.h>
#include <fcntl.h>
#include <locale.h>
#include <ncurses.h>
#include <signal.h>
#include <stdarg.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/select.h>
#include <sys/stat.h>
#include <sys/wait.h>
#include <time.h>
#include <unistd.h>

#include "axo_pixel.h"

#define VERSION "5.10 Ember"
#define MAXF 8
#define MAXW 200 /* the layout never grows past this on huge framebuffer consoles */
#define MAXH 64

/* ── probe records ─────────────────────────────────────────────────── */
typedef struct {
    char *f[MAXF];
    int n;
} Rec;
static Rec *recs;
static int nrecs;
static char engine[512];
static int linux_console;
static int dry_run;

static void die(const char *fmt, ...) {
    va_list ap;
    endwin();
    va_start(ap, fmt);
    vfprintf(stderr, fmt, ap);
    va_end(ap);
    fputc('\n', stderr);
    exit(1);
}

static char *xstrdup(const char *s) {
    char *r = strdup(s ? s : "");
    if (!r) die("out of memory");
    return r;
}

static void probe(void) {
    char cmd[640];
    snprintf(cmd, sizeof cmd, "'%s' --probe 2>/dev/null", engine);
    FILE *p = popen(cmd, "r");
    if (!p) die("auxo-tui: can't run %s", engine);
    for (int i = 0; i < nrecs; i++)
        for (int j = 0; j < recs[i].n; j++) free(recs[i].f[j]);
    free(recs);
    recs = NULL;
    nrecs = 0;
    int cap = 0;
    char *line = NULL;
    size_t len = 0;
    while (getline(&line, &len, p) > 0) {
        line[strcspn(line, "\n")] = 0;
        if (!*line) continue;
        if (nrecs == cap) {
            cap = cap ? cap * 2 : 256;
            recs = realloc(recs, cap * sizeof *recs);
            if (!recs) die("out of memory");
        }
        Rec *r = &recs[nrecs++];
        r->n = 0;
        char *rest = line, *tok; /* strsep keeps empty fields */
        while (r->n < MAXF && (tok = strsep(&rest, "\t")) != NULL) r->f[r->n++] = xstrdup(tok);
    }
    free(line);
    if (pclose(p) != 0 && nrecs == 0) die("auxo-tui: %s --probe failed", engine);
}

static const char *fld(Rec *r, int i) { return i < r->n ? r->f[i] : ""; }

static const char *sysval(const char *key) {
    for (int i = 0; i < nrecs; i++)
        if (!strcmp(fld(&recs[i], 0), "sys") && !strcmp(fld(&recs[i], 1), key)) return fld(&recs[i], 2);
    return "";
}

/* ── the answers (mirrors InstallConfig) ───────────────────────────── */
static struct {
    char keyboard[32], keymap[32], locale[32], timezone[64];
    char disk[64], mode[8], root_part[64], efi_part[64];
    int format_efi;
    char filesystem[8], desktop[64], style[64], accent[64], kernel[64], shell[64];
    char fullname[64], username[33], password[128], password2[128], root_password[128], hostname[64];
    char birthday[8]; /* MM-DD, optional */
    int encrypt; /* erase mode: LUKS2, a password at every start */
    char encrypt_password[128], encrypt_password2[128]; /* empty = the login password */
    char gpu[8]; /* auto | nvidia | open */
    char vpn[8], vpn_account[40], vpn_country[32], vpn_file[256]; /* vpn: "" | mullvad | file */
    int vpn_autoconnect;
    char extras[16][16];
    int nextras;
    char packages[64][64];
    int npackages;
} cfg;

static int has_extra(const char *k) {
    for (int i = 0; i < cfg.nextras; i++)
        if (!strcmp(cfg.extras[i], k)) return 1;
    return 0;
}
static void set_extra(const char *k, int on) {
    int i;
    for (i = 0; i < cfg.nextras; i++)
        if (!strcmp(cfg.extras[i], k)) break;
    if (on && i == cfg.nextras && cfg.nextras < 16) snprintf(cfg.extras[cfg.nextras++], 16, "%s", k);
    if (!on && i < cfg.nextras) {
        memmove(cfg.extras[i], cfg.extras[i + 1], (cfg.nextras - i - 1) * sizeof cfg.extras[0]);
        cfg.nextras--;
    }
}
static int has_pkg(const char *k) {
    for (int i = 0; i < cfg.npackages; i++)
        if (!strcmp(cfg.packages[i], k)) return 1;
    return 0;
}
static void set_pkg(const char *k, int on) {
    int i;
    for (i = 0; i < cfg.npackages; i++)
        if (!strcmp(cfg.packages[i], k)) break;
    if (on && i == cfg.npackages && cfg.npackages < 64) snprintf(cfg.packages[cfg.npackages++], 64, "%s", k);
    if (!on && i < cfg.npackages) {
        memmove(cfg.packages[i], cfg.packages[i + 1], (cfg.npackages - i - 1) * sizeof cfg.packages[0]);
        cfg.npackages--;
    }
}

static void defaults(void) {
    memset(&cfg, 0, sizeof cfg);
    strcpy(cfg.keyboard, "us");
    strcpy(cfg.keymap, "us");
    strcpy(cfg.locale, "en_US.UTF-8");
    strcpy(cfg.timezone, "UTC");
    strcpy(cfg.mode, "erase");
    strcpy(cfg.filesystem, "btrfs");
    strcpy(cfg.desktop, "hyprland");
    strcpy(cfg.style, "auxo");
    strcpy(cfg.accent, "blood");
    strcpy(cfg.kernel, "linux");
    strcpy(cfg.shell, "zsh");
    strcpy(cfg.hostname, "auxo");
    strcpy(cfg.gpu, "auto");
    for (int i = 0; i < nrecs; i++)
        if (!strcmp(fld(&recs[i], 0), "extra") && !strcmp(fld(&recs[i], 3), "1")) set_extra(fld(&recs[i], 1), 1);
}

/* ── colours ───────────────────────────────────────────────────────────
 * Logical colours. On the Linux console the 16 palette slots are re-programmed (\e]P) so the
 * Bloodmoon colours, the accent and Axo's greys all work as backgrounds too; elsewhere the
 * 256-colour cube is used. */
enum { K_BG, K_RED, K_OK, K_WARN, K_DARK, K_ACC, K_BRED, K_TEXT, K_WHITE, K_DIM, K_NCOL };
static int colours256;
static short phys256[K_NCOL] = {233, 160, 78, 214, 238, 160, 196, 251, 231, 244};
static short pairs[K_NCOL][K_NCOL];
static short npairs;
static char accent_hex[8] = "e11d2e";

static int hexval(const char *h, int i) {
    char b[3] = {h[i], h[i + 1], 0};
    return (int)strtol(b, NULL, 16);
}
static short to256(const char *hex) {
    int r = hexval(hex, 0), g = hexval(hex, 2), b = hexval(hex, 4);
    int q[3] = {r, g, b}, c[3];
    for (int i = 0; i < 3; i++) c[i] = q[i] < 48 ? 0 : q[i] < 115 ? 1 : (q[i] - 35) / 40;
    return (short)(16 + 36 * c[0] + 6 * c[1] + c[2]);
}
static void console_palette(void) {
    if (!linux_console) return;
    /* slot: 0 bg, 1 red, 2 ok, 3 warn, 4 dark grey, 5 accent, 6 bright red, 7 text;
       8-15 are the bold versions: 12 = dim text, 13 = accent (bold), 15 = white */
    const char *pal[16] = {"0c0709", "b3121f", "3fbf6a", "f0a020", "3d3236", accent_hex, "ff3b4a", "cfc6c9",
                           "2a2023", "ff4d5a", "5fe08a", "ffc04d", "8e8185", accent_hex, "ff7a85", "ffffff"};
    for (int i = 0; i < 16; i++) printf("\033]P%X%s", i, pal[i]);
    fflush(stdout);
}
static void set_accent_hex(const char *hex) {
    if (!hex || strlen(hex) < 7) return;
    snprintf(accent_hex, sizeof accent_hex, "%s", hex + 1);
    phys256[K_ACC] = to256(hex + 1);
    memset(pairs, 0, sizeof pairs); /* re-made on demand */
    npairs = 0;
    console_palette();
}
static short phys(int c) {
    if (colours256) return phys256[c];
    static const short lin[K_NCOL] = {0, 1, 2, 3, 4, 5, 6, 7, 7, 4};
    return lin[c];
}
static attr_t col(int fg, int bg) {
    if (!has_colors()) return (fg == K_ACC || fg == K_WHITE) ? A_BOLD : 0;
    if (!pairs[fg][bg]) {
        pairs[fg][bg] = ++npairs;
        init_pair(npairs, phys(fg), phys(bg));
    }
    attr_t a = COLOR_PAIR(pairs[fg][bg]);
    if (!colours256 && (fg == K_WHITE || fg == K_DIM)) a |= A_BOLD; /* bright slots 15 / 12 */
    return a;
}

/* ── drawing helpers, inside a centred box of at most MAXW × MAXH ──── */
static int OX, OY, W, H;
static FILE *tlog;

static void layout(void) {
    W = COLS < MAXW ? COLS : MAXW;
    H = LINES < MAXH ? LINES : MAXH;
    OX = (COLS - W) / 2;
    OY = (LINES - H) / 2;
}
static int u8len(const char *s) {
    int n = 0;
    for (; *s; s++) n += ((*s & 0xC0) != 0x80);
    return n;
}
/* The Linux console's built-in font has the IBM PC (cp437) glyphs: swap the few characters it
   lacks for ones it has. */
static const char *console_safe(const char *s, char *buf, size_t n) {
    static const char *swap[][2] = {{"✓", "√"}, {"▸", "►"}, {"●", "•"}, {"›", "»"}, {"…", "..."},
                                    {"—", "-"}, {"–", "-"}, {"✗", "x"}, {"’", "'"}, {"▲", "^"}, {"▌", "█"}};
    if (!linux_console) return s;
    size_t j = 0;
    while (*s && j < n - 4) {
        size_t k;
        for (k = 0; k < sizeof swap / sizeof *swap; k++) {
            size_t l = strlen(swap[k][0]);
            if (!strncmp(s, swap[k][0], l)) {
                size_t m = strlen(swap[k][1]);
                if (j + m >= n - 1) break;
                memcpy(buf + j, swap[k][1], m);
                j += m;
                s += l;
                break;
            }
        }
        if (k == sizeof swap / sizeof *swap) buf[j++] = *s++;
    }
    buf[j] = 0;
    return buf;
}
/* print at most `max` columns of a UTF-8 string */
static void put(int y, int x, attr_t a, const char *s, int max) {
    if (y < 0 || y >= H || x >= W) return;
    char safe[1024];
    s = console_safe(s, safe, sizeof safe);
    if (max < 0 || x + max > W) max = W - x;
    attron(a);
    move(OY + y, OX + x);
    int cols = 0;
    const char *p = s;
    while (*p && cols < max) {
        int l = 1;
        while ((p[l] & 0xC0) == 0x80) l++;
        addnstr(p, l);
        p += l;
        cols++;
    }
    attroff(a);
}
static void putf(int y, int x, attr_t a, const char *fmt, ...) {
    char b[1024];
    va_list ap;
    va_start(ap, fmt);
    vsnprintf(b, sizeof b, fmt, ap);
    va_end(ap);
    put(y, x, a, b, -1);
}
static void fill(int y, int x, int h, int w, attr_t a) {
    attron(a);
    for (int i = 0; i < h; i++) mvhline(OY + y + i, OX + x, ' ', w);
    attroff(a);
}
static void frame(int y, int x, int h, int w, attr_t a, const char *title, attr_t ta) {
    /* drawn with Unicode box characters: the Linux console's UTF-8 mode ignores ACS line drawing */
    char line[MAXW * 3 + 8];
    for (int i = 0; i < w - 2 && i < MAXW; i++) memcpy(line + i * 3, "─", 3);
    line[(w - 2 < MAXW ? w - 2 : MAXW) * 3] = 0;
    put(y, x, a, "┌", 1);
    put(y, x + 1, a, line, w - 2);
    put(y, x + w - 1, a, "┐", 1);
    for (int i = 1; i < h - 1; i++) {
        put(y + i, x, a, "│", 1);
        put(y + i, x + w - 1, a, "│", 1);
    }
    put(y + h - 1, x, a, "└", 1);
    put(y + h - 1, x + 1, a, line, w - 2);
    put(y + h - 1, x + w - 1, a, "┘", 1);
    if (title && *title) putf(y, x + 2, ta, " %s ", title);
}
/* word-wrap `s` into lines of `w` columns; returns the number of lines drawn (≤ maxl) */
static int wrap(int y, int x, int w, int maxl, attr_t a, const char *s) {
    char buf[1024];
    snprintf(buf, sizeof buf, "%s", s);
    int lines = 0;
    char *p = buf;
    while (*p && lines < maxl) {
        while (*p == ' ') p++;
        char *end = p, *brk = NULL;
        int c = 0;
        while (*end && c < w) {
            if (*end == ' ') brk = end;
            if (*end == '\n') { brk = end; break; }
            end++;
            while ((*end & 0xC0) == 0x80) end++;
            c++;
        }
        if (*end && *end != '\n' && brk && c >= w) end = brk;
        if (*end == '\n') end = brk ? brk : end;
        char save = *end;
        *end = 0;
        put(y + lines, x, a, p, w);
        lines++;
        *end = save;
        p = *end ? end + 1 : end;
    }
    return lines;
}

/* ── Axo ───────────────────────────────────────────────────────────── */
static int pixel_colour(char c) {
    switch (c) {
    case 'd': return K_DARK;
    case 'g': return K_TEXT;
    case 'r': return K_RED;
    case 'R': return K_BRED;
    case 'w': return K_WHITE;
    default: return K_BG; /* '.' and the visor 'k' */
    }
}
static int mood_index(const char *m) {
    for (int i = 0; i < (int)(sizeof AXO_MOODS / sizeof *AXO_MOODS); i++)
        if (!strcmp(AXO_MOODS[i], m)) return i;
    return 0;
}
/* small: half blocks, AXO_W × ceil(AXO_H/2) cells. A blink closes the eyes for a frame. */
static void axo_small(int y, int x, const char *mood, int blink) {
    const char **art = AXO_ART[blink ? mood_index("sleepy") : mood_index(mood)];
    for (int r = 0; r < AXO_H; r += 2)
        for (int c = 0; c < AXO_W; c++) {
            int top = pixel_colour(art[r][c]);
            int bot = r + 1 < AXO_H ? pixel_colour(art[r + 1][c]) : K_BG;
            int bg = bot == K_WHITE ? K_TEXT : bot == K_DIM ? K_DARK : bot;
            put(y + r / 2, x + c, col(top, bg), top == K_BG && bot == K_BG ? " " : "▀", 1);
        }
}
/* big: two columns per pixel, AXO_W*2 × AXO_H */
static void axo_big(int y, int x, const char *mood, int blink) {
    const char **art = AXO_ART[blink ? mood_index("sleepy") : mood_index(mood)];
    for (int r = 0; r < AXO_H; r++)
        for (int c = 0; c < AXO_W; c++) {
            char p = art[r][c];
            if (p == '.') continue;
            put(y + r, x + c * 2, col(p == 'k' ? K_BG : pixel_colour(p), K_BG), p == 'k' ? "  " : "██", 2);
        }
}

static const char *TIPS[] = {
    "After the install, open a terminal and type auxo-fetch to see your system. auxo-fetch --small is the mini one.",
    "Press Super and just type: apps, files, settings, maths (= 2^10) or a command (> htop).",
    "Super + / shows every keyboard shortcut in plain words.",
    "Type axo in a terminal and I'll teach you the Auxo commands, one by one.",
    "auxo-tweak changes almost anything: auxo-tweak look, auxo-tweak style mac, auxo-tweak mood frost.",
    "Type mood in the command center to turn the whole desktop a new colour.",
    "Auxo Browser is Firefox with uBlock Origin and no telemetry. It wears your accent colour.",
    "Super + E opens Auxo Files. Ctrl + H shows hidden files.",
    "auxo-update updates everything at once: system, Flatpaks and firmware.",
    "Something broken? Auxo Settings → Health finds and fixes common problems.",
    "Snapshots are an undo button: if an update goes wrong, pick an older one in the boot menu.",
    "Super + C opens the control center: Wi-Fi, Bluetooth, volume, night light.",
};
#define NTIPS ((int)(sizeof TIPS / sizeof *TIPS))

/* ── the frame: header, numbered steps, Axo, key bar ───────────────── */
static const char *STEPS[] = {"Welcome", "Language", "Keyboard", "Time zone", "Disk", "Desktop", "Look",
                              "Graphics", "System", "Apps", "VPN", "Account", "Review", "Install"};
#define NSTEPS ((int)(sizeof STEPS / sizeof *STEPS))
static const char *SAYS[NSTEPS] = {
    "Hi, I'm Axo! I'll walk you through it. Nothing changes until the very last step.",
    "Pick the language Auxo speaks. Type to search.",
    "Pick your keyboard. I switch this console to it right away, so you can test it.",
    "Where are you? Type a city: london, tokyo, new_york…",
    "This is the big one: where Auxo goes. Erasing wipes the whole disk.",
    "Hyprland with the Auxo Shell is my home. The desktop downloads during the install.",
    "Every accent has its own world. Watch the colours change as you move.",
    "I looked at your graphics card. Automatic picks the right driver, NVIDIA too.",
    "Not sure? The defaults are good. LTS kernels are the calm, steady choice.",
    "Space ticks an app. Press / to search every package there is.",
    "A VPN hides your traffic. Mullvad needs only its account number; Proton gives you a file.",
    "Your name and password. You'll need the password to change system settings.",
    "Last look! When you say go, I get to work on your disk.",
    "Installing… here are some tips while you wait.",
};
static const char *SAY_MOOD[NSTEPS] = {"wave", "happy", "happy", "think", "think", "happy", "happy",
                                       "think", "think", "happy", "think", "think", "think", "happy"};
static int cur_step;
#define SIDEW() (W >= 160 ? 32 : W >= 100 ? 26 : 22)
static const char *say_override;
static const char *mood_override;
static int MX, MY, MW, MH; /* the main panel's inside */

static void header(void) {
    fill(0, 0, H, W, col(K_TEXT, K_BG));
    put(0, 1, col(K_ACC, K_BG) | A_BOLD, "▲", 1);
    put(0, 3, col(K_WHITE, K_BG) | A_BOLD, "Auxo GNU/Linux", -1);
    char where[96];
    snprintf(where, sizeof where, "Step %d of %d: %s", cur_step + 1, NSTEPS, STEPS[cur_step]);
    const char *on = sysval("online");
    char net[64];
    snprintf(net, sizeof net, "%s%s", dry_run ? "dry run  ·  " : "", !strcmp(on, "1") ? "● Online" : "○ Offline (W for Wi-Fi)");
    int wx = (W - u8len(where)) / 2, nx = W - u8len(net) - 1;
    /* on a narrow console the step can't sit in the middle without running over the version:
       it moves right, and the version gets shorter (or goes) so nothing is drawn over */
    const char *ver = VERSION "  ·  Installer";
    if (wx < 18 + u8len(ver) + 2) ver = VERSION;
    if (wx < 18 + u8len(ver) + 2) wx = 18 + u8len(ver) + 2;
    if (wx + u8len(where) + 2 > nx) { ver = ""; wx = 18; }
    if (*ver) put(0, 18, col(K_DIM, K_BG), ver, -1);
    put(0, wx, col(K_TEXT, K_BG), where, -1);
    put(0, nx, col(!strcmp(on, "1") ? K_OK : K_WARN, K_BG), net, -1);
}
static void keybar(const char *keys) {
    fill(H - 1, 0, 1, W, col(K_TEXT, K_BG));
    /* "Key text  Key text": keys before each first space in a pair are bold */
    int x = 1;
    char b[256];
    snprintf(b, sizeof b, "%s", keys);
    for (char *tok = strtok(b, "|"); tok; tok = strtok(NULL, "|")) {
        char *sp = strchr(tok, ' ');
        if (sp) *sp = 0;
        put(H - 1, x, col(K_WHITE, K_DARK) | A_BOLD, " ", 1);
        put(H - 1, x + 1, col(K_WHITE, K_DARK) | A_BOLD, tok, -1);
        put(H - 1, x + 1 + u8len(tok), col(K_WHITE, K_DARK) | A_BOLD, " ", 1);
        x += 2;
        x += u8len(tok) + 1;
        if (sp) {
            put(H - 1, x, col(K_DIM, K_BG), sp + 1, -1);
            x += u8len(sp + 1);
        }
        x += 3;
    }
}
static int blink_now(void) { return (time(NULL) % 7) == 0; }

static void sidebar(void) {
    int sw = SIDEW();
    frame(2, 0, H - 3, sw, col(K_DARK, K_BG), "Steps", col(K_DIM, K_BG));
    for (int i = 0; i < NSTEPS; i++) {
        int y = 4 + i;
        if (y >= H - 2) break;
        attr_t a = i < cur_step ? col(K_TEXT, K_BG) : i == cur_step ? col(K_WHITE, K_DARK) | A_BOLD : col(K_DIM, K_BG);
        if (i == cur_step) {
            fill(y, 1, 1, sw - 2, col(K_WHITE, K_DARK));
            put(y, 1, col(K_ACC, K_DARK) | A_BOLD, "▌", 1);
        }
        putf(y, 3, a, "%2d  %s", i + 1, STEPS[i]);
        if (i < cur_step) put(y, sw - 4, col(K_OK, K_BG), "✓", 1);
    }
    const char *say = say_override ? say_override : SAYS[cur_step];
    const char *mood = mood_override ? mood_override : SAY_MOOD[cur_step];
    int ay = 4 + NSTEPS + 2;
    if (H - 2 - ay >= 9 + 5) {
        ay = H - 2 - ay >= 9 + 6 ? ay : ay - 1; /* room for Axo and what he says */
        axo_small(ay, (sw - AXO_W) / 2, mood, blink_now());
        put(ay + 10, 3, col(K_ACC, K_BG) | A_BOLD, "Axo", -1);
        wrap(ay + 11, 3, sw - 6, H - 3 - (ay + 11), col(K_TEXT, K_BG), say);
    } else {
        /* a small console: Axo's line goes at the bottom of the main panel */
        put(H - 3, sw + 2, col(K_ACC, K_BG) | A_BOLD, "Axo ›", -1);
        wrap(H - 3, sw + 8, W - sw - 10, 1, col(K_ACC, K_BG), say);
    }
    MX = sw + 3;
    MY = 4;
    MW = W - sw - 6;
    MH = H - 3 - MY - (H - 2 - ay >= 12 ? 0 : 1);
}
static void page(const char *title, const char *keys) {
    erase();
    header();
    int sw = SIDEW();
    frame(2, sw, H - 3, W - sw, col(K_DARK, K_BG), title, col(K_WHITE, K_BG) | A_BOLD);
    sidebar();
    keybar(keys);
}

static void log_screen(void) {
    if (!tlog) return;
    fprintf(tlog, "=== screen (step %d: %s)\n", cur_step + 1, STEPS[cur_step]);
    for (int y = 0; y < LINES; y++) {
        char row[1024];
        int n = 0;
        for (int x = 0; x < COLS && n < (int)sizeof row - 8; x++) {
            cchar_t cc;
            wchar_t wc[CCHARW_MAX + 1];
            attr_t a;
            short p;
            mvin_wch(y, x, &cc);
            getcchar(&cc, wc, &a, &p, NULL);
            char mb[8];
            int l = (int)wctomb(mb, wc[0] ? wc[0] : L' ');
            if (l <= 0) mb[0] = '?', l = 1;
            memcpy(row + n, mb, l);
            n += l;
        }
        while (n > 0 && row[n - 1] == ' ') n--;
        row[n] = 0;
        fprintf(tlog, "%s\n", row);
    }
    fflush(tlog);
}

/* every key goes through here: the resize, the screen log for tests, a blinking Axo */
static int key(void) {
    log_screen();
    timeout(500);
    for (;;) {
        int k = getch();
        if (k == ERR) {
            /* every couple of seconds, repaint every line: if something else wrote to the console
               (a boot message, another program), the screen heals itself without a flicker */
            static int idle;
            if (++idle % 4 == 0) redrawwin(stdscr);
            return ERR; /* lets callers redraw (Axo blinks) */
        }
        if (k == KEY_RESIZE) {
            layout();
            return KEY_RESIZE;
        }
        if (tlog) fprintf(tlog, "key %d\n", k);
        return k;
    }
}

static void run_outside(const char *cmd) {
    def_prog_mode();
    endwin();
    if (linux_console) printf("\033]R"); /* the normal palette for the program we run */
    printf("\033[0m\033[2J\033[H");
    fflush(stdout);
    int rc = system(cmd);
    (void)rc;
    reset_prog_mode();
    console_palette();
    clearok(stdscr, TRUE);
    refresh();
}
static void wifi(void) {
    run_outside("command -v nmtui >/dev/null && nmtui || { echo 'nmtui is missing'; sleep 2; }");
    probe(); /* online now? (and new disks, if one was plugged in) */
}

/* ── lists ─────────────────────────────────────────────────────────── */
typedef struct {
    char key[64];
    char label[96];
    char info[160];
    int off;     /* greyed out; info says why */
    int on;      /* ticked (MULTI) */
    int heading; /* a group title, not selectable */
} Item;
enum { MULTI = 1, SEARCH = 2, REPO = 4 };
typedef void (*MoveFn)(Item *);

static int match(Item *it, const char *q) {
    if (!*q) return 1;
    if (it->heading) return 0;
    char a[400];
    snprintf(a, sizeof a, "%s %s %s", it->key, it->label, it->info);
    for (char *p = a; *p; p++) *p = (char)tolower((unsigned char)*p);
    char qq[64];
    snprintf(qq, sizeof qq, "%s", q);
    for (char *p = qq; *p; p++) *p = (char)tolower((unsigned char)*p);
    return strstr(a, qq) != NULL;
}


/* ── longer explanations, shown beside a list on wide screens ──────── */
static const char *HELP[][2] = {
    /* disk */
    {"erase", "Auxo takes the whole disk. Everything on it (other systems, files, partitions) is deleted and the "
              "disk is set up from scratch: a boot partition and one partition for Auxo.\n\nPick this for a new PC, "
              "a spare disk, or when you don't need anything that's on it. It's the simplest and safest choice."},
    {"manual", "Install Auxo on one partition you choose and keep the rest of the disk as it is, for example to keep "
               "Windows next to Auxo.\n\nThe partition you pick is formatted, so everything on it is deleted. Make the "
               "partition first (at least 20 GB) with a tool like GParted or Windows Disk Management."},
    {"btrfs", "The modern choice, and Auxo's default. Files are compressed on the fly, so they take less space, and "
              "Auxo takes a snapshot before every update.\n\nIf an update breaks something, pick an older snapshot in "
              "the boot menu and you're back where you were. Recommended for almost everyone."},
    {"ext4", "The classic Linux filesystem: simple, fast and very well tested. No snapshots or compression.\n\n"
             "Pick it if you know you want it, or for an old or very small disk."},
    {"xfs", "A filesystem built for big files and big disks, often used on servers. Good for video work and "
            "large game libraries. No snapshots, and it can't be made smaller later."},
    {"plain", "The disk isn't encrypted: the PC starts straight to the login screen.\n\nYour files are still "
              "protected by your password while Auxo is running, but someone who takes the disk out can read it."},
    {"crypt", "Everything on the disk except the small boot partition is encrypted (LUKS2). The PC asks for the "
              "disk password every time it starts, before the login screen.\n\nPick it for a laptop you carry around. "
              "If you lose the password, nobody can get your files back."},
    /* desktops */
    {"hyprland", "Auxo's own desktop: Hyprland with the Auxo Shell. Windows tile next to each other automatically, "
                 "with smooth animations, and there's a launcher, a control center, widgets and Axo on the desktop.\n\n"
                 "You pick a style next: Auxo, Windows, Mac, Retro, Neon, Tiling, Zen, Obsidian, Pixel or Eclipse. Needs a "
                 "graphics card that does 3D (almost every PC from the last 10 years)."},
    {"sway", "A calm tiling desktop driven by the keyboard, riced by Auxo. Lighter than Hyprland and it works on "
             "any graphics, even in a virtual machine without 3D."},
    {"gnome", "The GNOME desktop: clean and simple, with its own app overview and settings. Uses GDM, GNOME's own "
              "login screen. A good pick if you've used Ubuntu or Fedora."},
    {"xfce", "Light and traditional: a panel, a menu and windows you move with the mouse. Great on older or slower "
             "PCs and laptops."},
    {"cinnamon", "A familiar desktop if you come from Windows: a taskbar at the bottom, a start menu and a system "
                 "tray. Made by Linux Mint."},
    {"i3", "The classic tiling window manager for X11, riced by Auxo. Everything is done from the keyboard. For "
           "people who already know i3."},
    {"chrono", "Chrono is rxvy's own Wayland desktop. It's built from source during the install, so it takes longer "
               "to install than the others."},
    {"none", "No desktop: Auxo starts to a text console. Handy for servers and for building your own setup. Add a "
             "desktop any time later with: auxo-tweak desktop hyprland"},
    /* layouts */
    {"auxo", "Auxo's own look: a floating bar at the top that you can build yourself (Settings, Bar & dock) and a "
             "dock for your apps at the bottom."},
    {"neon", "Cyberpunk: a flat bar along the top, window borders that glow pink and cyan and slowly turn, sharp "
             "corners and monospaced type, on the Neon wallpaper."},
    {"tiling", "For people who live on the keyboard: a thin flat bar with workspaces, CPU and memory, no dock, tight "
               "square windows that tile, Fira Code everywhere."},
    {"zen", "Calm and dark: one small pill at the bottom with the clock, wide gaps between windows, no borders, "
            "nothing that glows or blinks, and slow, soft movement over dark misty mountains."},
    {"obsidian", "Black glass and red light: a flat panel along the bottom, square corners, a hard red edge on the "
                 "window you're in and nothing on the rest, on the Obsidian wallpaper."},
    {"pixel", "Auxo's pixel look over a pixel city at night: square menus with hard shadows, the pixel font, crisp "
              "borders and windows that snap like an old game."},
    {"eclipse", "Black and white only: a thin floating bar, a dock that hides until you need it, silver window edges "
                "and the Eclipse moon. Every colour stays grey."},
    {"windows", "A taskbar at the bottom with a start button, search, pinned apps and the tray. Feels at home if you "
                "come from Windows 10 or 11."},
    {"mac", "A menu bar at the top and a dock at the bottom with your apps. Feels at home if you come from macOS."},
    {"retro", "A grey 3D taskbar with a Start menu, title bars on every window, pixel icons and its own sounds. "
              "Like 1998, just faster."},
    /* graphics */
    {"auto", "Auxo looks at your graphics card and installs the right driver: Mesa for AMD and Intel, and NVIDIA's "
             "own driver if you have a GeForce or RTX card.\n\nPick this unless you know you need something else."},
    {"nvidia", "NVIDIA's own driver, for GeForce and RTX cards. Best performance for games, and Hyprland needs it on "
               "NVIDIA. Downloaded during the install, so you need internet."},
    {"open", "Only open source drivers: Mesa for AMD and Intel, and nouveau for NVIDIA. Nouveau is slow on newer "
             "NVIDIA cards, so pick this only if you have a reason to."},
    /* kernels */
    {"linux", "The current Void Linux kernel: new hardware support and regular updates. The default, and right for "
              "most PCs."},
    {"linux-lts", "The long-term support kernel: fewer changes, very stable. Good for older hardware or if you want "
                  "nothing to change under you."},
    {"linux-mainline", "The newest kernel there is. Best support for brand-new hardware, but it changes the most."},
    /* shells */
    {"bash", "The standard shell on most Linux systems. Every guide online uses it."},
    {"zsh", "Like bash, with better completion and suggestions as you type. Auxo sets it up with a nice prompt."},
    {"fish", "A friendly shell that suggests commands as you type and works well out of the box. Its scripts work "
             "a bit differently from bash."},
    /* vpn */
    {"mullvad", "Mullvad VPN: no email, no name, just an account number. Auxo sets up WireGuard with it and can connect "
                "every time the PC starts."},
    {"proton", "Proton VPN: download a WireGuard config file from your Proton account and Auxo uses it."},
    {NULL, NULL}};
static const char *help_for(const char *key) {
    for (int i = 0; HELP[i][0]; i++)
        if (!strcmp(HELP[i][0], key)) return HELP[i][1];
    return NULL;
}

static int repo_search(const char *q, Item **items, int *n, int *cap);

/* returns the chosen index (single), 0 (MULTI: done), -1 back, -2 W/F-keys handled outside */
static int pick(const char *title, const char *intro, Item **itemsp, int *np, int start, int flags, MoveFn moved) {
    Item *items = *itemsp;
    int n = *np, cap = *np;
    char q[64] = "";
    int searching = 0, sel = start < 0 ? 0 : start, top = 0;
    int vis[2048];
    for (;;) {
        items = *itemsp;
        n = *np;
        int nv = 0;
        for (int i = 0; i < n && nv < 2048; i++)
            if (!*q || match(&items[i], q)) vis[nv++] = i;
        int repo_row = (flags & REPO) && *q && !strcmp(sysval("online"), "1");
        int rows = nv + repo_row;
        /* keep the cursor on something selectable */
        int pos = 0;
        for (int i = 0; i < nv; i++)
            if (vis[i] == sel) pos = i;
        if (nv && (vis[pos] != sel)) sel = vis[pos];
        page(title, flags & MULTI ? "↑↓ move|Space tick|/ search|Enter done|Esc back|W Wi-Fi"
                                  : "↑↓ move|Enter choose|type to search|Esc back|W Wi-Fi");
        int y = MY;
        /* wide screens: the list on the left, what the highlighted entry is on the right */
        int full_w = MW, dw = MW >= 110 ? (MW * 2) / 5 : 0;
        if (dw > 70) dw = 70;
        if (dw) MW = full_w - dw - 3;
        if (intro) y += wrap(y, MX, MW, 6, col(K_TEXT, K_BG), intro) + 1;
        if (flags & (SEARCH | MULTI)) {
            put(y, MX, col(searching ? K_ACC : K_DIM, K_BG), "Search: ", -1);
            putf(y, MX + 8, col(K_WHITE, K_BG), "%s%s", q, searching ? "█" : "");
            if (!*q && !searching) put(y, MX + 8, col(K_DIM, K_BG), flags & MULTI ? "press /" : "start typing", -1);
            y += 2;
        }
        int label_w = 8;
        for (int i = 0; i < nv; i++)
            if (!items[vis[i]].heading && u8len(items[vis[i]].label) + 2 > label_w) label_w = u8len(items[vis[i]].label) + 2;
        if (label_w > MW / 2) label_w = MW / 2;
        int list_h = MY + MH - y - (dw ? 1 : 3); /* without the side pane, the last rows describe the entry */
        if (list_h < 3) list_h = 3;
        int cur = repo_row && sel == -9 ? nv : pos;
        if (cur < top) top = cur;
        if (cur >= top + list_h) top = cur - list_h + 1;
        for (int r = 0; r < list_h && top + r < rows; r++) {
            int idx = top + r;
            int yy = y + r;
            if (idx == nv) { /* "search the repository" */
                int h = sel == -9;
                attr_t a = h ? col(K_WHITE, K_DARK) | A_BOLD : col(K_ACC, K_BG);
                if (h) fill(yy, MX, 1, MW, a);
                putf(yy, MX + 1, a, "+ Search every package for \"%s\"…", q);
                continue;
            }
            Item *it = &items[vis[idx]];
            if (it->heading) {
                put(yy, MX, col(K_DIM, K_BG) | A_BOLD, it->label, MW);
                continue;
            }
            int h = vis[idx] == sel && sel != -9;
            attr_t a = h ? col(K_WHITE, K_DARK) | A_BOLD : it->off ? col(K_DIM, K_BG) : col(K_TEXT, K_BG);
            if (h) fill(yy, MX, 1, MW, a);
            int x = MX + 1;
            if (flags & MULTI) {
                put(yy, x, h ? a : col(it->on ? K_ACC : K_DIM, K_BG) | A_BOLD, it->on ? "[x]" : "[ ]", 3);
                x += 4;
            } else {
                put(yy, x, h ? col(K_ACC, K_DARK) | A_BOLD : a, h ? "▸" : " ", 1);
                x += 2;
            }
            int lw = label_w;
            put(yy, x, a | (it->off ? 0 : A_BOLD), it->label, lw);
            put(yy, x + lw + 1, h ? col(K_TEXT, K_DARK) : col(K_DIM, K_BG), it->info, MW - (x - MX) - lw - 2);
        }
        if (rows > list_h) putf(y + list_h, MX + MW - 12, col(K_DIM, K_BG), "%d/%d", cur + 1, rows);
        if (dw) {
            int px = MX + MW + 3;
            frame(MY - 1, px - 1, MH + 1, dw + 2, col(K_DARK, K_BG), "About this choice", col(K_DIM, K_BG));
            if (sel >= 0 && sel < n && !items[sel].heading) {
                Item *it = &items[sel];
                int yy = MY + 1;
                yy += wrap(yy, px + 1, dw - 2, 2, col(K_WHITE, K_BG) | A_BOLD, it->label) + 1;
                const char *hp = help_for(it->key);
                char para[2048];
                snprintf(para, sizeof para, "%s", hp ? hp : *it->info ? it->info : "");
                for (char *ln = strtok(para, "\n"); ln && yy < MY + MH - 1; ln = strtok(NULL, "\n"))
                    yy += wrap(yy, px + 1, dw - 2, MY + MH - 1 - yy, col(K_TEXT, K_BG), ln) + 1;
                if (it->off) put(MY + MH - 2, px + 1, col(K_WARN, K_BG), "Not available right now", dw - 2);
            } else if (sel == -9)
                wrap(MY + 1, px + 1, dw - 2, 6, col(K_TEXT, K_BG), "Search all of Void Linux's packages (over 14,000) for this name and add one to the install.");
            MW = full_w;
        } else if (sel >= 0 && sel < n && *items[sel].info && MW - label_w - 8 < u8len(items[sel].info)) {
            put(MY + MH - 2, MX, col(K_ACC, K_BG) | A_BOLD, "›", 1);
            wrap(MY + MH - 2, MX + 2, MW - 2, 2, col(K_TEXT, K_BG), items[sel].info);
        }
        if (!nv && !repo_row) put(y, MX + 1, col(K_DIM, K_BG), "Nothing matches. Backspace to search again.", -1);
        refresh();
        int k = key();
        if (k == ERR || k == KEY_RESIZE) continue;
        int move = 0;
        if (searching || (!(flags & MULTI) && (flags & SEARCH))) {
            if (k == KEY_BACKSPACE || k == 127 || k == 8) {
                if (*q) q[strlen(q) - 1] = 0;
                else searching = 0;
                continue;
            }
            if (k >= 32 && k < 127 && !(k == ' ' && (flags & MULTI)) && !(k == 'W' && !searching && !*q)) {
                size_t l = strlen(q);
                if (l < sizeof q - 1) q[l] = (char)k, q[l + 1] = 0;
                searching = 1;
                sel = -1;
                for (int i = 0; i < n; i++)
                    if (match(&items[i], q) && !items[i].heading) { sel = i; break; }
                if (sel < 0 && repo_row) sel = -9;
                continue;
            }
        }
        switch (k) {
        case KEY_UP: move = -1; break;
        case KEY_DOWN: move = 1; break;
        case KEY_PPAGE: move = -list_h; break;
        case KEY_NPAGE: move = list_h; break;
        case KEY_HOME: move = -100000; break;
        case KEY_END: move = 100000; break;
        case '/':
            if (flags & (MULTI | SEARCH)) searching = 1;
            break;
        case 'W': case 'w':
            if (!searching) wifi();
            break;
        case 27:
            if (*q || searching) { q[0] = 0; searching = 0; break; }
            return -1;
        case ' ':
            if ((flags & MULTI) && sel >= 0 && !items[sel].off && !items[sel].heading) {
                items[sel].on = !items[sel].on;
                if (moved) moved(&items[sel]);
            }
            break;
        case '\n': case KEY_ENTER: case '\r':
            if (sel == -9) {
                repo_search(q, itemsp, np, &cap);
                q[0] = 0;
                searching = 0;
                sel = *np - 1;
                break;
            }
            if (flags & MULTI) {
                if (searching) { searching = 0; break; }
                return 0;
            }
            if (sel >= 0 && !items[sel].off) return sel;
            break;
        }
        if (move) {
            /* walk visible rows, skipping headings and greyed-out entries in single lists */
            int p = sel == -9 ? nv : pos;
            int step = move > 0 ? 1 : -1, left = abs(move);
            while (left > 0) {
                int np2 = p + step;
                if (np2 < 0 || np2 >= rows) break;
                p = np2;
                if (p < nv && items[vis[p]].heading) continue;
                left--;
            }
            sel = p == nv ? -9 : vis[p];
            if (moved && sel >= 0) moved(&items[sel]);
        }
    }
}

static Item *items_alloc(int n) {
    Item *it = calloc(n ? n : 1, sizeof *it);
    if (!it) die("out of memory");
    return it;
}
static int count(const char *kind) {
    int n = 0;
    for (int i = 0; i < nrecs; i++) n += !strcmp(fld(&recs[i], 0), kind);
    return n;
}
static Rec *nth(const char *kind, int k) {
    for (int i = 0; i < nrecs; i++)
        if (!strcmp(fld(&recs[i], 0), kind) && k-- == 0) return &recs[i];
    return NULL;
}

/* a single choice from one probe kind: label = field `lf`, info = field `inf` */
static int choose(const char *kind, const char *title, const char *intro, int lf, int inf, char *out, size_t outsz,
                  int flags, MoveFn moved) {
    int n = count(kind);
    Item *it = items_alloc(n);
    int start = 0;
    for (int i = 0; i < n; i++) {
        Rec *r = nth(kind, i);
        snprintf(it[i].key, sizeof it[i].key, "%s", fld(r, 1));
        snprintf(it[i].label, sizeof it[i].label, "%s", fld(r, lf));
        snprintf(it[i].info, sizeof it[i].info, "%s", inf >= 0 ? fld(r, inf) : "");
        if (!strcmp(it[i].key, out)) start = i;
    }
    int r = pick(title, intro, &it, &n, start, flags, moved);
    if (r >= 0) snprintf(out, outsz, "%s", it[r].key);
    free(it);
    return r;
}

/* ── the repository search (any package, when online) ──────────────── */
static int repo_search(const char *q, Item **items, int *n, int *cap) {
    char cmd[256], safe[64];
    int j = 0;
    for (const char *p = q; *p && j < 60; p++)
        if (isalnum((unsigned char)*p) || strchr("+-._", *p)) safe[j++] = *p;
    safe[j] = 0;
    if (!*safe) return 0;
    page("Apps: searching", "please wait");
    putf(MY, MX, col(K_ACC, K_BG), "Looking for \"%s\" in the Void repositories…", safe);
    refresh();
    snprintf(cmd, sizeof cmd, "xbps-query -Rs '%s' 2>/dev/null | head -n 200", safe);
    FILE *p = popen(cmd, "r");
    Item *res = items_alloc(200);
    int nr = 0;
    char line[512];
    while (p && fgets(line, sizeof line, p) && nr < 200) {
        /* "[-] name-1.2_1    description" */
        char *s = line + (line[0] == '[' ? 4 : 0);
        char *sp = strpbrk(s, " \t");
        if (!sp) continue;
        *sp = 0;
        char *dash = strrchr(s, '-');
        if (dash) *dash = 0;
        char *d = sp + 1;
        while (*d == ' ' || *d == '\t') d++;
        d[strcspn(d, "\n")] = 0;
        snprintf(res[nr].key, sizeof res[nr].key, "%s", s);
        snprintf(res[nr].label, sizeof res[nr].label, "%s", s);
        snprintf(res[nr].info, sizeof res[nr].info, "%s", d);
        res[nr].on = has_pkg(s);
        nr++;
    }
    if (p) pclose(p);
    if (!nr) {
        snprintf(res[0].label, sizeof res[0].label, "No package matches \"%s\".", safe);
        res[0].heading = 1;
        nr = 1;
    }
    char title[96];
    snprintf(title, sizeof title, "Apps: \"%s\"", safe);
    pick(title, "Space ticks the packages to add, Enter goes back to the list.", &res, &nr, 0, MULTI, NULL);
    for (int i = 0; i < nr; i++) {
        if (res[i].heading) continue;
        int found = -1;
        for (int k = 0; k < *n; k++)
            if (!strcmp((*items)[k].key, res[i].key) && !(*items)[k].heading) found = k;
        if (found >= 0) { (*items)[found].on = res[i].on; continue; }
        if (!res[i].on) continue;
        if (*n >= *cap) {
            *cap = *cap * 2 + 8;
            *items = realloc(*items, *cap * sizeof **items);
            if (!*items) die("out of memory");
        }
        (*items)[(*n)++] = res[i];
    }
    free(res);
    return 0;
}

/* ── text input ────────────────────────────────────────────────────── */
typedef struct {
    const char *label, *hint;
    char *buf;
    size_t size;
    int secret;
} Field;
static void str_lower_user(const char *full, char *out, size_t n) {
    size_t j = 0;
    for (const char *p = full; *p && *p != ' ' && j < n - 1; p++)
        if (isalnum((unsigned char)*p)) out[j++] = (char)tolower((unsigned char)*p);
    out[j] = 0;
}
static int valid_user(const char *u) {
    static const char *reserved[] = {"root", "bin", "daemon", "nobody", "anon", "_greeter", "sys", "adm"};
    if (!*u || strlen(u) > 32 || !(islower((unsigned char)u[0]) || u[0] == '_')) return 0;
    for (const char *p = u; *p; p++)
        if (!(islower((unsigned char)*p) || isdigit((unsigned char)*p) || *p == '_' || *p == '-')) return 0;
    for (size_t i = 0; i < sizeof reserved / sizeof *reserved; i++)
        if (!strcmp(u, reserved[i])) return 0;
    return 1;
}
static int valid_host(const char *h) {
    size_t l = strlen(h);
    if (!l || l > 63 || h[0] == '-' || h[l - 1] == '-') return 0;
    for (const char *p = h; *p; p++)
        if (!(isalnum((unsigned char)*p) || *p == '-')) return 0;
    return 1;
}

static int valid_bday(const char *b) {
    if (!*b) return 1;
    int m, d;
    char extra;
    if (strlen(b) != 5 || sscanf(b, "%2d-%2d%c", &m, &d, &extra) != 2) return 0;
    static const int days[] = {31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31};
    return m >= 1 && m <= 12 && d >= 1 && d <= days[m - 1];
}

static int account(void) {
    Field f[] = {
        {"Your name", "shown on the login screen", cfg.fullname, sizeof cfg.fullname, 0},
        {"Username", "lowercase: letters, digits, - and _", cfg.username, sizeof cfg.username, 0},
        {"Password", "", cfg.password, sizeof cfg.password, 1},
        {"Password again", "", cfg.password2, sizeof cfg.password2, 1},
        {"Root password", "optional: empty = locked, use sudo", cfg.root_password, sizeof cfg.root_password, 1},
        {"Computer name", "letters, digits and -", cfg.hostname, sizeof cfg.hostname, 0},
        {"Birthday (optional)", "MM-DD, like 07-14: Axo celebrates it", cfg.birthday, sizeof cfg.birthday, 0},
    };
    int nf = 7, at = 0, user_typed = cfg.username[0] != 0;
    const char *err = "";
    for (;;) {
        page("Account", "↑↓ Tab field|Enter next|Esc back");
        int y = MY;
        for (int i = 0; i < nf; i++) {
            int h = i == at;
            put(y, MX, col(h ? K_ACC : K_TEXT, K_BG) | (h ? A_BOLD : 0), f[i].label, -1);
            int bw = MW - 2 - u8len(f[i].hint);
            bw = bw > 44 ? 44 : bw < 24 ? 24 : bw;
            fill(y + 1, MX, 1, bw, col(K_WHITE, h ? K_DARK : K_BG));
            char shown[160];
            if (f[i].secret) {
                size_t l = strlen(f[i].buf);
                if (l > sizeof shown - 1) l = sizeof shown - 1;
                memset(shown, '*', l);
                shown[l] = 0;
            } else
                snprintf(shown, sizeof shown, "%s", f[i].buf);
            putf(y + 1, MX + 1, col(K_WHITE, h ? K_DARK : K_BG), "%s%s", shown, h ? "█" : "");
            if (*f[i].hint) put(y + 1, MX + bw + 2, col(K_DIM, K_BG), f[i].hint, MW - bw - 2);
            y += MH >= nf * 3 + 2 ? 3 : 2;      /* a small console: no gap between the boxes */
        }
        if (*err) wrap(y, MX, MW, 2, col(K_BRED, K_BG) | A_BOLD, err);
        refresh();
        int k = key();
        if (k == ERR || k == KEY_RESIZE) continue;
        Field *c = &f[at];
        size_t l = strlen(c->buf);
        if (k == 27) return -1;
        if (k == KEY_UP || k == KEY_BTAB) { at = (at + nf - 1) % nf; continue; }
        if (k == KEY_DOWN || k == '\t') { at = (at + 1) % nf; continue; }
        if (k == KEY_BACKSPACE || k == 127 || k == 8) {
            if (l) c->buf[l - 1] = 0;
        } else if (k >= 32 && k < 127 && l < c->size - 1 && !(k == ':' && at < 2)) {
            c->buf[l] = (char)k;
            c->buf[l + 1] = 0;
            if (at == 1) user_typed = 1;
        } else if (k == '\n' || k == KEY_ENTER || k == '\r') {
            if (at < nf - 1) { at++; continue; }
            err = !valid_user(cfg.username) ? "Username: lowercase letters, digits, - and _, starting with a letter (not root or a system name)."
                  : !*cfg.password ? "The password can't be empty."
                  : strcmp(cfg.password, cfg.password2) ? "The passwords don't match."
                  : !valid_host(cfg.hostname) ? "Computer name: letters, digits and -, up to 63 characters."
                  : !valid_bday(cfg.birthday) ? "Birthday: MM-DD, like 07-14 (or leave it empty)."
                  : "";
            if (!*err) return 0;
            at = !valid_user(cfg.username) ? 1 : !*cfg.password || strcmp(cfg.password, cfg.password2) ? 2
                 : !valid_host(cfg.hostname) ? 5 : 6;
            if (at == 2) cfg.password[0] = cfg.password2[0] = 0; /* type both again */
            continue;
        }
        if (at == 0 && !user_typed) str_lower_user(cfg.fullname, cfg.username, sizeof cfg.username);
        err = "";
    }
}

/* the disk password (encrypted install); returns 0, or -1 for back */
static int crypt_password(void) {
    Field f[] = {
        {"Disk password", "empty: the same as your login password", cfg.encrypt_password, sizeof cfg.encrypt_password, 1},
        {"Disk password again", "", cfg.encrypt_password2, sizeof cfg.encrypt_password2, 1},
    };
    int nf = 2, at = 0;
    const char *err = "";
    for (;;) {
        page("Disk: password", "↑↓ Tab field|Enter next|Esc back");
        int y = MY;
        wrap(y, MX, MW, 3, col(K_TEXT, K_BG), "The PC asks for this every time it starts, before the login screen. "
             "Leave it empty to use your login password. If you lose it, nobody can get your files back.");
        y += 4;
        for (int i = 0; i < nf; i++) {
            int h = i == at;
            put(y, MX, col(h ? K_ACC : K_TEXT, K_BG) | (h ? A_BOLD : 0), f[i].label, -1);
            int bw = 44;
            fill(y + 1, MX, 1, bw, col(K_WHITE, h ? K_DARK : K_BG));
            char shown[160];
            size_t l = strlen(f[i].buf);
            if (l > sizeof shown - 1) l = sizeof shown - 1;
            memset(shown, '*', l);
            shown[l] = 0;
            putf(y + 1, MX + 1, col(K_WHITE, h ? K_DARK : K_BG), "%s%s", shown, h ? "█" : "");
            if (*f[i].hint) put(y + 1, MX + bw + 2, col(K_DIM, K_BG), f[i].hint, MW - bw - 2);
            y += 3;
        }
        if (*err) wrap(y, MX, MW, 2, col(K_BRED, K_BG) | A_BOLD, err);
        refresh();
        int k = key();
        if (k == ERR || k == KEY_RESIZE) continue;
        Field *c = &f[at];
        size_t l = strlen(c->buf);
        if (k == 27) return -1;
        if (k == KEY_UP || k == KEY_BTAB) { at = (at + nf - 1) % nf; continue; }
        if (k == KEY_DOWN || k == '\t') { at = (at + 1) % nf; continue; }
        if (k == KEY_BACKSPACE || k == 127 || k == 8) {
            if (l) c->buf[l - 1] = 0;
        } else if (k >= 32 && k < 127 && l < c->size - 1) {
            c->buf[l] = (char)k;
            c->buf[l + 1] = 0;
        } else if (k == '\n' || k == KEY_ENTER || k == '\r') {
            if (at < nf - 1) { at++; continue; }
            if (strcmp(cfg.encrypt_password, cfg.encrypt_password2)) {
                err = "The disk passwords don't match.";
                cfg.encrypt_password[0] = cfg.encrypt_password2[0] = 0;
                at = 0;
                continue;
            }
            return 0;
        }
        err = "";
    }
}

/* a yes/no box over the page; returns 1 for yes */
static int ask(const char *title, const char *text, const char *yes, const char *no, int danger) {
    int choice = 0;
    for (;;) {
        int w = MW > 64 ? 64 : MW, h = 9;
        int x = MX + (MW - w) / 2, y = MY + (MH - h) / 2;
        fill(y, x, h, w, col(K_TEXT, K_BG));
        frame(y, x, h, w, col(danger ? K_BRED : K_ACC, K_BG), title, col(danger ? K_BRED : K_ACC, K_BG) | A_BOLD);
        wrap(y + 2, x + 3, w - 6, 3, col(K_WHITE, K_BG), text);
        char b1[64], b2[64];
        snprintf(b1, sizeof b1, "  %s  ", no);
        snprintf(b2, sizeof b2, "  %s  ", yes);
        int bx = x + w - 4 - u8len(b1) - u8len(b2) - 2;
        put(y + h - 2, bx, choice == 0 ? col(K_BG, K_TEXT) | A_BOLD : col(K_TEXT, K_DARK), b1, -1);
        put(y + h - 2, bx + u8len(b1) + 2, choice == 1 ? col(K_WHITE, danger ? K_RED : K_ACC) | A_BOLD : col(K_TEXT, K_DARK), b2, -1);
        refresh();
        int k = key();
        if (k == KEY_LEFT || k == KEY_RIGHT || k == '\t') choice = !choice;
        else if (k == '\n' || k == KEY_ENTER || k == '\r') return choice;
        else if (k == 27 || k == 'n' || k == 'N') return 0;
        else if (k == 'y' || k == 'Y') choice = 1;
    }
}

/* ── JSON out ──────────────────────────────────────────────────────── */
static void jstr(FILE *f, const char *s) {
    fputc('"', f);
    for (; *s; s++) {
        unsigned char c = (unsigned char)*s;
        if (c == '"' || c == '\\') fprintf(f, "\\%c", c);
        else if (c < 0x20) fprintf(f, "\\u%04x", c);
        else fputc(c, f);
    }
    fputc('"', f);
}
static int write_config(const char *path) {
    int fd = open(path, O_WRONLY | O_CREAT | O_TRUNC, 0600); /* passwords inside */
    if (fd < 0) return -1;
    FILE *f = fdopen(fd, "w");
    struct { const char *k, *v; } s[] = {
        {"keyboard", cfg.keyboard}, {"locale", cfg.locale}, {"timezone", cfg.timezone}, {"disk", cfg.disk},
        {"mode", cfg.mode}, {"root_part", cfg.root_part}, {"efi_part", cfg.efi_part},
        {"filesystem", cfg.filesystem}, {"desktop", cfg.desktop}, {"style", cfg.style}, {"accent", cfg.accent},
        {"kernel", cfg.kernel}, {"shell", cfg.shell}, {"fullname", cfg.fullname}, {"username", cfg.username},
        {"password", cfg.password}, {"root_password", cfg.root_password}, {"hostname", cfg.hostname},
        {"birthday", cfg.birthday}, {"encrypt_password", cfg.encrypt ? cfg.encrypt_password : ""}, {"vpn", cfg.vpn}, {"vpn_account", cfg.vpn_account}, {"vpn_country", cfg.vpn_country}, {"vpn_file", cfg.vpn_file},
    };
    fputs("{\n", f);
    for (size_t i = 0; i < sizeof s / sizeof *s; i++) {
        fprintf(f, "  \"%s\": ", s[i].k);
        jstr(f, s[i].v);
        fputs(",\n", f);
    }
    fprintf(f, "  \"encrypt\": %s,\n", cfg.encrypt ? "true" : "false");
    fprintf(f, "  \"vpn_autoconnect\": %s,\n", cfg.vpn_autoconnect ? "true" : "false");
    fprintf(f, "  \"format_efi\": %s,\n  \"extras\": [", cfg.format_efi ? "true" : "false");
    for (int i = 0; i < cfg.nextras; i++) {
        if (i) fputs(", ", f);
        jstr(f, cfg.extras[i]);
    }
    fputs("],\n  \"packages\": [", f);
    for (int i = 0; i < cfg.npackages; i++) {
        if (i) fputs(", ", f);
        jstr(f, cfg.packages[i]);
    }
    fputs("]\n}\n", f);
    return fclose(f);
}

/* ── JSON in: the engine's @@ values ───────────────────────────────── */
static const char *jparse_str(const char *p, char *out, size_t n) {
    size_t j = 0;
    if (*p != '"') return NULL;
    for (p++; *p && *p != '"'; p++) {
        unsigned c = (unsigned char)*p;
        if (c == '\\') {
            p++;
            switch (*p) {
            case 'n': c = ' '; break;
            case 't': c = ' '; break;
            case 'u': {
                char h[5] = {0};
                for (int i = 0; i < 4 && p[1]; i++) h[i] = *++p;
                c = (unsigned)strtol(h, NULL, 16);
                break;
            }
            default: c = (unsigned char)*p;
            }
        }
        /* UTF-8 encode */
        char mb[4];
        int l = 0;
        if (c >= 0xD800 && c < 0xE000) c = '?';
        if (c < 0x80) mb[l++] = (char)c;
        else if (c < 0x800) mb[l++] = (char)(0xC0 | c >> 6), mb[l++] = (char)(0x80 | (c & 63));
        else mb[l++] = (char)(0xE0 | c >> 12), mb[l++] = (char)(0x80 | ((c >> 6) & 63)), mb[l++] = (char)(0x80 | (c & 63));
        for (int i = 0; i < l && j < n - 1; i++) out[j++] = mb[i];
    }
    out[j] = 0;
    return *p == '"' ? p + 1 : p;
}
/* a JSON array of strings → up to max entries */
static int jparse_list(const char *p, char out[][160], int max) {
    int n = 0;
    while (*p && *p != '[') p++;
    if (*p) p++;
    while (*p && n < max) {
        while (*p == ' ' || *p == ',') p++;
        if (*p != '"') break;
        p = jparse_str(p, out[n++], 160);
        if (!p) break;
    }
    return n;
}

/* ── install ───────────────────────────────────────────────────────── */
static char steps[32][160], notes[16][160], logl[200][160], errmsg[512];
static int nsteps, nnotes, nlog, step_at = -1;
static double pct;

static void install_screen(int tip, int failed) {
    page(failed ? "Install: something went wrong" : step_at >= nsteps && nsteps ? "Install: done" : "Installing",
         failed ? "Enter back|L full log|S shell" : "the install runs on its own: just wait");
    int big = MW >= 70 && MH >= 18;
    int ax = MX + MW - (big ? AXO_W * 2 : AXO_W) - 1;
    int lx = MX, lw = (big ? ax - 3 : MX + MW - AXO_W - 3) - MX;
    int y = MY;
    for (int i = 0; i < nsteps && y < MY + MH - 9; i++, y++) {
        const char *mark = i < step_at ? "✓" : i == step_at ? "▸" : "·";
        int c = i < step_at ? K_OK : i == step_at ? (failed ? K_BRED : K_ACC) : K_DIM;
        put(y, lx, col(c, K_BG) | A_BOLD, mark, 1);
        put(y, lx + 2, col(i == step_at ? K_WHITE : i < step_at ? K_TEXT : K_DIM, K_BG) | (i == step_at ? A_BOLD : 0), steps[i], lw - 2);
    }
    y++;
    int bw = lw - 7;
    if (bw > 4) {
        int fillw = (int)(pct * bw + 0.5);
        fill(y, lx, 1, bw, col(K_TEXT, K_DARK));
        fill(y, lx, 1, fillw, col(K_TEXT, failed ? K_RED : K_ACC));
        putf(y, lx + bw + 1, col(K_WHITE, K_BG) | A_BOLD, "%3d%%", (int)(pct * 100 + 0.5));
    }
    y += 2;
    /* Axo: thinking while it works, a tip every few seconds */
    const char *mood = failed ? "oops" : (time(NULL) / 3) % 4 == 0 ? "think" : "happy";
    if (big) axo_big(MY, ax, mood, blink_now());
    else axo_small(MY, ax, mood, blink_now());
    int ty = MY + (big ? AXO_H : 9) + 1;
    int tx = big ? ax - 2 : ax - 4, tw = MX + MW - tx;
    if (failed) wrap(y, lx, lw, 4, col(K_BRED, K_BG) | A_BOLD, errmsg);
    else if (ty < MY + MH - 2) {
        put(ty, tx, col(K_ACC, K_BG) | A_BOLD, "Axo's tip", -1);
        wrap(ty + 1, tx, tw, MY + MH - ty - 1, col(K_TEXT, K_BG), TIPS[tip % NTIPS]);
    }
    /* the newest log lines */
    int ly = failed ? y + 5 : y, lh = MY + MH - ly;
    if (lh > 0) {
        int first = nlog - lh < 0 ? 0 : nlog - lh;
        for (int i = first; i < nlog; i++) put(ly + i - first, lx, col(K_DIM, K_BG), logl[i], lw);
    }
    refresh();
}

static void add_log(const char *s) {
    if (nlog == 200) {
        memmove(logl, logl + 50, 150 * sizeof logl[0]);
        nlog = 150;
    }
    snprintf(logl[nlog++], 160, "%s", s);
}

static void on_line(char *line) {
    line[strcspn(line, "\r\n")] = 0;
    /* rsync's progress uses \r; keep the last part */
    char *cr = strrchr(line, '\r');
    if (cr) line = cr + 1;
    if (!strncmp(line, "@@steps ", 8)) nsteps = jparse_list(line + 8, steps, 32);
    else if (!strncmp(line, "@@notes ", 8)) nnotes = jparse_list(line + 8, notes, 16);
    else if (!strncmp(line, "@@step ", 7)) step_at = atoi(line + 7);
    else if (!strncmp(line, "@@pct ", 6)) pct = atof(line + 6);
    else if (!strncmp(line, "@@error ", 8)) jparse_str(line + 8, errmsg, sizeof errmsg);
    else if (!strncmp(line, "@@done ", 7)) {
        char more[16][160];
        int m = jparse_list(line + 7, more, 16);
        for (int i = 0; i < m && nnotes < 16; i++) memcpy(notes[nnotes++], more[i], 160);
        step_at = nsteps;
        pct = 1;
    } else if (*line)
        add_log(line);
}

static int install(const char *conf) {
    nsteps = nnotes = nlog = 0;
    step_at = -1;
    pct = 0;
    errmsg[0] = 0;
    int fds[2];
    if (pipe(fds) < 0) return -1;
    pid_t pid = fork();
    if (pid == 0) {
        dup2(fds[1], 1);
        dup2(fds[1], 2);
        close(fds[0]);
        int nul = open("/dev/null", O_RDONLY);
        if (nul >= 0) dup2(nul, 0);
        if (dry_run) execl(engine, engine, "--config", conf, "--no-tui", "--progress", "--dry-run", (char *)NULL);
        else execl(engine, engine, "--config", conf, "--no-tui", "--progress", (char *)NULL);
        printf("@@error \"can't start %s\"\n", engine);
        _exit(127);
    }
    close(fds[1]);
    char buf[8192];
    size_t have = 0;
    int tip = 0;
    time_t last_tip = time(NULL);
    int status = 0;
    for (;;) {
        fd_set rf;
        FD_ZERO(&rf);
        FD_SET(fds[0], &rf);
        struct timeval tv = {0, 250000};
        int r = select(fds[0] + 1, &rf, NULL, NULL, &tv);
        if (r > 0) {
            ssize_t got = read(fds[0], buf + have, sizeof buf - 1 - have);
            if (got <= 0) break;
            have += (size_t)got;
            buf[have] = 0;
            char *start = buf, *nl;
            while ((nl = strchr(start, '\n'))) {
                *nl = 0;
                on_line(start);
                start = nl + 1;
            }
            have = strlen(start);
            memmove(buf, start, have + 1);
            if (have > sizeof buf / 2) { /* a huge line without \n (rsync progress) */
                on_line(buf);
                have = 0;
            }
        }
        if (time(NULL) - last_tip >= 9) {
            tip++;
            last_tip = time(NULL);
        }
        install_screen(tip, 0);
        timeout(0);
        int k = getch();
        if (k == KEY_RESIZE) layout();
    }
    close(fds[0]);
    waitpid(pid, &status, 0);
    if (tlog) {
        log_screen();
        fprintf(tlog, "engine exit %d\n", WIFEXITED(status) ? WEXITSTATUS(status) : -1);
    }
    if (WIFEXITED(status) && WEXITSTATUS(status) == 0 && step_at >= nsteps) return 0;
    if (!*errmsg) {
        snprintf(errmsg, sizeof errmsg, "The installer stopped (exit %d). ", WIFEXITED(status) ? WEXITSTATUS(status) : -1);
        if (nlog) strncat(errmsg, logl[nlog - 1], sizeof errmsg - strlen(errmsg) - 1);
    }
    return -1;
}

/* ── pages ─────────────────────────────────────────────────────────── */
static const char *BANNER[] = {
    " █████╗ ██╗   ██╗██╗  ██╗ ██████╗ ",
    "██╔══██╗██║   ██║╚██╗██╔╝██╔═══██╗",
    "███████║██║   ██║ ╚███╔╝ ██║   ██║",
    "██╔══██║██║   ██║ ██╔██╗ ██║   ██║",
    "██║  ██║╚██████╔╝██╔╝ ██╗╚██████╔╝",
    "╚═╝  ╚═╝ ╚═════╝ ╚═╝  ╚═╝ ╚═════╝ ",
};

/* the first screen (and the menu after a failed install): 0 install, -1 quit */
static int welcome(void) {
    const char *opts[] = {"Install Auxo GNU/Linux", "Connect to Wi-Fi", "Open a shell", "Reboot", "Power off"};
    const char *desc[] = {"Start the installer", "Pick a network and type its password (needed for the desktop download)",
                          "A root shell on the live system; type exit to come back here", "Restart the computer", "Turn the computer off"};
    int sel = 0, nopt = 5;
    for (;;) {
        erase();
        fill(0, 0, H, W, col(K_TEXT, K_BG));
        int big = H >= 26 && W >= 76;
        int bw = 34, aw = big ? AXO_W * 2 : AXO_W;
        int total = aw + 4 + bw;
        int x0 = (W - total) / 2, y0 = big ? (H - 24) / 2 : 1;
        if (y0 < 0) y0 = 0;
        if (big) axo_big(y0 + 1, x0, "wave", blink_now());
        else axo_small(y0 + 1, x0, "wave", blink_now());
        int bx = x0 + aw + 4;
        for (int i = 0; i < 6; i++) put(y0 + 1 + i, bx, col(K_WHITE, K_BG) | A_BOLD, BANNER[i], -1);
        put(y0 + 8, bx, col(K_WHITE, K_BG) | A_BOLD, "GNU/Linux", -1);
        put(y0 + 8, bx + 10, col(K_DIM, K_BG), "· " VERSION, -1);
        const char *on = sysval("online");
        put(y0 + 9, bx, col(!strcmp(on, "1") ? K_OK : K_WARN, K_BG),
            !strcmp(on, "1") ? "● online: the desktop downloads during the install" : "○ offline: connect for a desktop", -1);
        int my = big ? y0 + AXO_H + 2 : y0 + 14;
        int mw = 64 < W - 4 ? 64 : W - 4, mx = (W - mw) / 2;
        for (int i = 0; i < nopt; i++) {
            int h = i == sel;
            attr_t a = h ? col(K_WHITE, K_DARK) | A_BOLD : col(K_TEXT, K_BG);
            if (h) fill(my + i, mx, 1, mw, a);
            if (h) put(my + i, mx, col(K_ACC, K_DARK) | A_BOLD, "▌", 1);
            putf(my + i, mx + 2, a, "%s", opts[i]);
            if (h && *desc[i] && my + nopt + 1 < H - 1) put(my + nopt + 1, mx + 2, col(K_DIM, K_BG), desc[i], mw);
        }
        int tw = W - bx - 2 < 52 ? W - bx - 2 : 52;
        int ty = y0 + 11;
        ty += wrap(ty, bx, tw, big ? 4 : 2, col(K_TEXT, K_BG),
                   "This puts Auxo on your computer. It takes about 10 to 20 minutes and asks a few questions first: "
                   "language, disk, desktop and your account. Axo, the little robot, helps you along the way.") + 1;
        if (big) wrap(ty, bx, tw, 3, col(K_DIM, K_BG),
                      "Nothing on your disk changes until you confirm on the Review page. Press Esc on any page to go back.");
        keybar("↑↓ move|Enter choose|W Wi-Fi");
        refresh();
        int k = key();
        if (k == KEY_UP) sel = (sel + nopt - 1) % nopt;
        else if (k == KEY_DOWN) sel = (sel + 1) % nopt;
        else if (k == 'w' || k == 'W') wifi();
        else if (k == '\n' || k == KEY_ENTER || k == '\r') {
            if (sel == 0) return 0;
            if (sel == 1) wifi();
            if (sel == 2) run_outside("echo 'Type exit to go back to the installer.'; ${SHELL:-/bin/sh} -l");
            if (sel == 3 || sel == 4) {
                if (dry_run) return -1;
                endwin();
                execlp(sel == 3 ? "reboot" : "poweroff", sel == 3 ? "reboot" : "poweroff", (char *)NULL);
            }
        }
    }
}

static void keyboard_moved(Item *it) { (void)it; }

static int disk_page(void) {
    int efi = !strcmp(sysval("efi"), "1");
    for (;;) {
        int n = count("disk");
        Item *it = items_alloc(n + 1);
        int start = 0;
        for (int i = 0; i < n; i++) {
            Rec *r = nth("disk", i);
            snprintf(it[i].key, sizeof it[i].key, "%s", fld(r, 1));
            snprintf(it[i].label, sizeof it[i].label, "%s  %s", fld(r, 1), fld(r, 2));
            snprintf(it[i].info, sizeof it[i].info, "%s%s%s%s", fld(r, 3), *fld(r, 4) ? " · " : "", fld(r, 4),
                     strcmp(fld(r, 5), "1") ? "" : "");
            if (strcmp(fld(r, 5), "1")) {
                it[i].off = 1;
                snprintf(it[i].info, sizeof it[i].info, "%s — %s", fld(r, 3), fld(r, 6));
            }
            if (!strcmp(it[i].key, cfg.disk)) start = i;
        }
        if (!n) {
            snprintf(it[0].label, sizeof it[0].label, "No disks found. Plug one in and press R.");
            it[0].heading = 1;
            n = 1;
        }
        while (start < n && it[start].off) start++;
        int r = pick("Disk", "Pick the disk to install Auxo on. Disks are listed with their size and model, so you can tell them apart: an NVMe drive is usually the fast one inside the PC, a USB stick is the one Auxo is running from right now. Nothing is written yet; the disk is only changed after the Review page.", &it, &n, start, 0, NULL);
        if (r < 0) { free(it); return -1; }
        snprintf(cfg.disk, sizeof cfg.disk, "%s", it[r].key);
        free(it);
        /* how: erase, or a partition of your own */
        int nparts = 0;
        for (int i = 0; i < nrecs; i++)
            nparts += !strcmp(fld(&recs[i], 0), "part") && !strcmp(fld(&recs[i], 1), cfg.disk);
        Item how[2] = {{"erase", "Erase the whole disk", "recommended: a clean start", 0, 0, 0},
                       {"manual", "Use a partition I choose", "advanced: keeps the rest of the disk", 0, 0, 0}};
        int nh = 2;
        if (!nparts) {
            how[1].off = 1;
            snprintf(how[1].info, sizeof how[1].info, "this disk has no partitions");
        }
        Item *hp = how;
        char intro[200];
        snprintf(intro, sizeof intro, "%s: erase it, or install on one of its partitions?", cfg.disk);
        r = pick("Disk: how", intro, &hp, &nh, !strcmp(cfg.mode, "manual"), 0, NULL);
        if (r < 0) continue;
        snprintf(cfg.mode, sizeof cfg.mode, "%s", how[r].key);
        if (r == 1) {
            Item *pp = items_alloc(nparts);
            int np = 0;
            for (int i = 0; i < nrecs; i++) {
                Rec *pr = &recs[i];
                if (strcmp(fld(pr, 0), "part") || strcmp(fld(pr, 1), cfg.disk)) continue;
                snprintf(pp[np].key, sizeof pp[np].key, "%s", fld(pr, 2));
                snprintf(pp[np].label, sizeof pp[np].label, "%s  %s", fld(pr, 2), fld(pr, 3));
                snprintf(pp[np].info, sizeof pp[np].info, "%s %s", fld(pr, 4), fld(pr, 5));
                np++;
            }
            r = pick("Disk: partition for Auxo", "Pick the partition Auxo goes on. It is formatted, so everything on it is deleted. Other partitions on this disk (like Windows) stay as they are. It needs at least 20 GB.", &pp, &np, 0, 0, NULL);
            if (r < 0) { free(pp); continue; }
            snprintf(cfg.root_part, sizeof cfg.root_part, "%s", pp[r].key);
            if (efi) {
                int st = 0;
                for (int i = 0; i < np; i++)
                    if (strstr(pp[i].info, "vfat")) { st = i; break; }
                r = pick("Disk: EFI partition", "Pick the EFI partition: the small FAT32 partition the PC boots from. If Windows or another Linux is on this disk, use the one they already use; Auxo adds itself next to them.",
                         &pp, &np, st, 0, NULL);
                if (r < 0) { free(pp); continue; }
                snprintf(cfg.efi_part, sizeof cfg.efi_part, "%s", pp[r].key);
                cfg.format_efi = !strstr(pp[r].info, "vfat");
            }
            free(pp);
            if (!strcmp(cfg.root_part, cfg.efi_part)) {
                ask("Disk", "The partition for Auxo and the EFI partition must be different.", "OK", "Back", 0);
                continue;
            }
        }
        Item fs[3] = {{"btrfs", "btrfs", "compressed, with bootable snapshots (recommended)", 0, 0, 0},
                      {"ext4", "ext4", "simple and proven", 0, 0, 0}, {"xfs", "xfs", "fast with big files", 0, 0, 0}};
        int nfs = 3;
        Item *fp = fs;
        r = pick("Disk: filesystem", "How files are stored on the disk. If you are not sure, keep btrfs: it compresses your files and gives you an undo button for updates.", &fp, &nfs, !strcmp(cfg.filesystem, "ext4") ? 1 : !strcmp(cfg.filesystem, "xfs") ? 2 : 0, 0, NULL);
        if (r < 0) continue;
        snprintf(cfg.filesystem, sizeof cfg.filesystem, "%s", fs[r].key);
        if (strcmp(cfg.filesystem, "btrfs")) set_extra("snapshots", 0);
        cfg.encrypt = 0;
        if (!strcmp(cfg.mode, "erase")) {
            Item enc[2] = {{"plain", "Don't encrypt", "the PC starts straight to the login screen", 0, 0, 0},
                           {"crypt", "Encrypt the disk", "a password every time the PC starts", 0, 0, 0}};
            int ne = 2;
            Item *ep = enc;
            r = pick("Disk: encryption", "Encrypt the disk so nobody can read it without a password, even if the PC "
                     "or the disk is stolen. Good for laptops. The PC then asks for that password every time it starts.",
                     &ep, &ne, 0, 0, NULL);
            if (r < 0) continue;
            if (r == 1) {
                if (crypt_password() < 0) continue;
                cfg.encrypt = 1;
            }
        }
        return 0;
    }
}

static int desktop_page(void) {
    int online = !strcmp(sysval("online"), "1");
    const char *local = sysval("local_desktops");
    for (;;) {
        int n = count("desk");
        Item *it = items_alloc(n);
        int start = 0;
        for (int i = 0; i < n; i++) {
            Rec *r = nth("desk", i);
            snprintf(it[i].key, sizeof it[i].key, "%s", fld(r, 1));
            snprintf(it[i].label, sizeof it[i].label, "%s", fld(r, 2));
            snprintf(it[i].info, sizeof it[i].info, "%s", fld(r, 3));
            if (!strcmp(fld(r, 4), "1") && !online) {
                it[i].off = 1;
                snprintf(it[i].info, sizeof it[i].info, "needs internet: press W to connect");
            }
            if (!strcmp(it[i].key, cfg.desktop)) start = i;
        }
        (void)local;
        while (start < n && it[start].off) start++;
        if (start >= n) start = n - 1;
        int r = pick("Desktop", online ? "Pick the desktop you want to use every day. It downloads during the install (a few hundred MB). You can switch to another desktop later in Auxo Settings, so this choice is not forever."
                                       : "You're offline: connect (W) to install a desktop, or get a text console now.",
                     &it, &n, start, 0, NULL);
        if (r < 0) { free(it); return -1; }
        snprintf(cfg.desktop, sizeof cfg.desktop, "%s", it[r].key);
        free(it);
        online = !strcmp(sysval("online"), "1");
        if (strcmp(cfg.desktop, "hyprland")) return 0;
        if (choose("style", "Desktop: layout", "Pick a style: where the bar and menu sit, how windows look and move, and the wallpaper. Your apps and keys are the same in every style. Switch any time in Settings, Desktop.",
                   2, 3, cfg.style, sizeof cfg.style, 0, NULL) >= 0)
            return 0;
    }
}

static void accent_moved(Item *it) {
    for (int i = 0; i < nrecs; i++)
        if (!strcmp(fld(&recs[i], 0), "acc") && !strcmp(fld(&recs[i], 1), it->key)) set_accent_hex(fld(&recs[i], 2));
}
static int look_page(void) {
    char before[64];
    snprintf(before, sizeof before, "%s", cfg.accent);
    int r = choose("acc", "Look", "Pick an accent colour. It colours the whole desktop: the bar, buttons, the login screen, the boot menu and the wallpaper. The colours on this screen change as you move, so you can see it right away.", 3, 4,
                   cfg.accent, sizeof cfg.accent, 0, accent_moved);
    Item cur;
    snprintf(cur.key, sizeof cur.key, "%s", r < 0 ? before : cfg.accent);
    accent_moved(&cur);
    return r < 0 ? -1 : 0;
}

static int graphics_page(void) {
    char found[512] = "";
    int nv = 0, n = count("gpu");
    for (int i = 0; i < n; i++) {
        Rec *r = nth("gpu", i);
        nv |= !strcmp(fld(r, 1), "nvidia");
        if (strlen(found) + strlen(fld(r, 2)) + 4 < sizeof found)
            strcat(strcat(found, *found ? " · " : ""), fld(r, 2));
    }
    char intro[700];
    snprintf(intro, sizeof intro, "Found: %s\nThe graphics driver makes games and the desktop run smoothly. Automatic picks the right one for this card.", *found ? found : "no graphics card (a virtual machine?)");
    int online = !strcmp(sysval("online"), "1");
    Item g[3] = {
        {"auto", "Automatic (recommended)", "", 0, 0, 0},
        {"nvidia", "NVIDIA's own driver", "for GeForce / RTX cards (needs internet)", 0, 0, 0},
        {"open", "Open source only", "Mesa (AMD, Intel) and nouveau for NVIDIA", 0, 0, 0},
    };
    snprintf(g[0].info, sizeof g[0].info, "%s", nv ? "NVIDIA found: its driver is installed (Hyprland needs it)"
                                                    : "the right Mesa driver for your card");
    if (!online) g[1].off = 1, snprintf(g[1].info, sizeof g[1].info, "needs internet: press W to connect");
    int ng = 3;
    Item *gp = g;
    int r = pick("Graphics", intro, &gp, &ng, !strcmp(cfg.gpu, "nvidia") ? 1 : !strcmp(cfg.gpu, "open") ? 2 : 0, 0, NULL);
    if (r < 0) return -1;
    snprintf(cfg.gpu, sizeof cfg.gpu, "%s", g[r].key);
    set_extra("drivers", r != 2);
    set_extra("nvidia", r == 1);
    return 0;
}

static int system_page(void) {
    for (;;) {
        if (choose("kern", "System: kernel", "The kernel is the core of the system that talks to your hardware. The default is right for almost every PC; you can install another one later.", 1, 2, cfg.kernel, sizeof cfg.kernel, 0, NULL) < 0)
            return -1;
        if (choose("shell", "System: shell", "The shell is the program that runs your commands in the terminal. All three work well; pick bash if you follow guides online, zsh if you want nicer suggestions.", 1, 2, cfg.shell, sizeof cfg.shell, 0, NULL) >= 0)
            return 0;
    }
}

static int apps_page(void) {
    int online = !strcmp(sysval("online"), "1");
    int ne = count("extra"), na = count("app");
    int cap = ne + na + 2 + 64, n = 0;
    Item *it = items_alloc(cap);
    snprintf(it[n].label, sizeof it[n].label, "Extras");
    it[n++].heading = 1;
    for (int i = 0; i < ne; i++) {
        Rec *r = nth("extra", i);
        if (!strcmp(fld(r, 1), "drivers") || !strcmp(fld(r, 1), "nvidia")) continue; /* the Graphics page */
        if (!strcmp(fld(r, 1), "snapshots") && strcmp(cfg.filesystem, "btrfs")) continue;
        Item *x = &it[n++];
        snprintf(x->key, sizeof x->key, "extra:%s", fld(r, 1));
        snprintf(x->label, sizeof x->label, "%s", fld(r, 1));
        snprintf(x->info, sizeof x->info, "%s", fld(r, 2));
        x->on = has_extra(fld(r, 1));
        if (!strcmp(fld(r, 4), "1") && !online) {
            x->off = 1;
            x->on = 0;
            snprintf(x->info, sizeof x->info, "needs internet: %s", fld(r, 2));
        }
    }
    snprintf(it[n].label, sizeof it[n].label, "%s", online ? "Apps" : "Apps (need internet: press W to connect)");
    it[n++].heading = 1;
    for (int i = 0; i < na; i++) {
        Rec *r = nth("app", i);
        Item *x = &it[n++];
        snprintf(x->key, sizeof x->key, "%s", fld(r, 1));
        snprintf(x->label, sizeof x->label, "%s", fld(r, 1));
        snprintf(x->info, sizeof x->info, "%s", fld(r, 2));
        x->on = has_pkg(fld(r, 1));
        x->off = !online;
    }
    for (int i = 0; i < cfg.npackages; i++) { /* found by an earlier search */
        int known = 0;
        for (int k = 0; k < n; k++) known |= !strcmp(it[k].key, cfg.packages[i]);
        if (!known && n < cap) {
            Item *x = &it[n++];
            snprintf(x->key, sizeof x->key, "%s", cfg.packages[i]);
            snprintf(x->label, sizeof x->label, "%s", cfg.packages[i]);
            snprintf(x->info, sizeof x->info, "added from a search");
            x->on = 1;
        }
    }
    int r = pick("Apps", "Extras and apps to install with Auxo. Space ticks or unticks one; / searches. Everything here can also be added later from the App Store, so only pick what you know you want.", &it, &n, 1, MULTI | REPO, NULL);
    if (r < 0) { free(it); return -1; }
    cfg.npackages = 0;
    for (int i = 0; i < n; i++) {
        if (it[i].heading) continue;
        if (!strncmp(it[i].key, "extra:", 6)) set_extra(it[i].key + 6, it[i].on);
        else if (it[i].on) set_pkg(it[i].key, 1);
    }
    free(it);
    return 0;
}

/* ── VPN ───────────────────────────────────────────────────────────── */
static int digits16(const char *s) {
    int n = 0;
    for (; *s; s++) {
        if (isdigit((unsigned char)*s)) n++;
        else if (*s != ' ') return 0;
    }
    return n == 16;
}
/* a few text boxes and one tick box (connect at startup); 0 ok, -1 back */
static int vpn_form(const char *title, const char *intro, Field *f, int nf) {
    int at = 0;
    const char *err = "";
    for (;;) {
        page(title, "↑↓ Tab field|Space tick|Enter next|Esc back|F2 shell (mount a USB)");
        int y = MY + wrap(MY, MX, MW, 4, col(K_TEXT, K_BG), intro) + 1;
        for (int i = 0; i <= nf; i++) {
            int h = i == at;
            if (i == nf) { /* the tick box */
                put(y, MX, col(h ? K_ACC : K_TEXT, K_BG) | A_BOLD, cfg.vpn_autoconnect ? "[x]" : "[ ]", 3);
                put(y, MX + 4, col(h ? K_ACC : K_TEXT, K_BG) | (h ? A_BOLD : 0), "Connect at every startup", -1);
                put(y + 1, MX + 4, col(K_DIM, K_BG), "off: connect from the network menu (or: auxo-tweak vpn on)", MW - 4);
                y += 3;
                break;
            }
            put(y, MX, col(h ? K_ACC : K_TEXT, K_BG) | (h ? A_BOLD : 0), f[i].label, -1);
            int bw = MW > 60 ? 60 : MW;
            fill(y + 1, MX, 1, bw, col(K_WHITE, h ? K_DARK : K_BG));
            putf(y + 1, MX + 1, col(K_WHITE, h ? K_DARK : K_BG), "%s%s", f[i].buf, h ? "█" : "");
            if (*f[i].hint) put(y + 2, MX, col(K_DIM, K_BG), f[i].hint, MW);
            y += 4;
        }
        if (*err) wrap(y, MX, MW, 2, col(K_BRED, K_BG) | A_BOLD, err);
        refresh();
        int k = key();
        if (k == ERR || k == KEY_RESIZE) continue;
        if (k == 27) return -1;
        if (k == KEY_F(2)) {
            run_outside("echo 'Mount the USB stick, for example: mount /dev/sdb1 /mnt  (lsblk lists them). Then type exit.'; ${SHELL:-/bin/sh} -l");
            continue;
        }
        if (k == KEY_UP || k == KEY_BTAB) { at = (at + nf) % (nf + 1); continue; }
        if (k == KEY_DOWN || k == '\t') { at = (at + 1) % (nf + 1); continue; }
        if (at == nf) {
            if (k == ' ') cfg.vpn_autoconnect = !cfg.vpn_autoconnect;
            else if (k == '\n' || k == KEY_ENTER || k == '\r') {
                err = !strcmp(cfg.vpn, "mullvad") && !digits16(cfg.vpn_account) ? "The Mullvad account number is 16 digits (mullvad.net → Account)."
                      : !strcmp(cfg.vpn, "file") && !*cfg.vpn_file ? "Type the path of the file."
                      : !strcmp(cfg.vpn, "file") && !dry_run && access(cfg.vpn_file, R_OK) ? "That file isn't there. Press F2 for a shell to mount the USB stick first."
                      : "";
                if (!*err) return 0;
                at = 0;
            }
            continue;
        }
        Field *c = &f[at];
        size_t l = strlen(c->buf);
        if (k == KEY_BACKSPACE || k == 127 || k == 8) {
            if (l) c->buf[l - 1] = 0;
        } else if (k >= 32 && k < 127 && l < c->size - 1) {
            c->buf[l] = (char)k;
            c->buf[l + 1] = 0;
        } else if (k == '\n' || k == KEY_ENTER || k == '\r')
            at++;
        err = "";
    }
}

static int vpn_page(void) {
    int online = !strcmp(sysval("online"), "1");
    for (;;) {
        Item v[3] = {{"", "No VPN", "you can add one any time: auxo-tweak vpn", 0, 0, 0},
                     {"mullvad", "Mullvad", "just your account number: I fetch the WireGuard servers", 0, 0, 0},
                     {"file", "Proton VPN or a config file", "a WireGuard .conf or OpenVPN .ovpn file, on a USB stick", 0, 0, 0}};
        if (!online) v[1].off = 1, snprintf(v[1].info, sizeof v[1].info, "needs internet: press W to connect");
        int nv = 3;
        Item *vp = v;
        int r = pick("VPN", "A VPN sends your traffic through an encrypted tunnel, so your internet provider and Wi-Fi networks can't see what you do. Set one up now and it is ready on the first boot, or skip this and add one later in Settings, VPN.", &vp, &nv,
                     !strcmp(cfg.vpn, "mullvad") ? 1 : !strcmp(cfg.vpn, "file") ? 2 : 0, 0, NULL);
        if (r < 0) return -1;
        snprintf(cfg.vpn, sizeof cfg.vpn, "%s", v[r].key);
        if (r == 0) return 0;
        if (r == 1) {
            Field f[] = {{"Account number", "16 digits, from mullvad.net → Account", cfg.vpn_account, sizeof cfg.vpn_account, 0},
                         {"Country (optional)", "a code or name: se, us, de, japan… empty = a few fast ones", cfg.vpn_country, sizeof cfg.vpn_country, 0}};
            if (vpn_form("VPN: Mullvad", "Mullvad makes a WireGuard key for this PC and adds a few servers. "
                                         "Your account number stays out of every log.", f, 2) == 0)
                return 0;
        } else {
            Field f[] = {{"File", "for example /mnt/proton-ch-12.conf (F2 opens a shell to mount the USB)", cfg.vpn_file, sizeof cfg.vpn_file, 0}};
            if (vpn_form("VPN: config file", "Proton VPN: on another device, open account.protonvpn.com → Downloads → "
                                             "WireGuard, pick GNU/Linux and a server, download the file and copy it to a USB stick. "
                                             "Any other WireGuard .conf or OpenVPN .ovpn works too.", f, 1) == 0)
                return 0;
        }
    }
}

static int review_page(void) {
    for (;;) {
        page("Review", "Enter install|Esc back");
        char disk[200], extras[400] = "", apps[600] = "";
        if (!strcmp(cfg.mode, "erase")) snprintf(disk, sizeof disk, "ERASE %s: everything on it is deleted", cfg.disk);
        else snprintf(disk, sizeof disk, "%s as /%s%s", cfg.root_part, *cfg.efi_part ? ", EFI " : "", cfg.efi_part);
        for (int i = 0; i < cfg.nextras; i++)
            snprintf(extras + strlen(extras), sizeof extras - strlen(extras), "%s%s", i ? ", " : "", cfg.extras[i]);
        for (int i = 0; i < cfg.npackages; i++)
            snprintf(apps + strlen(apps), sizeof apps - strlen(apps), "%s%s", i ? ", " : "", cfg.packages[i]);
        char desk[160];
        snprintf(desk, sizeof desk, "%s%s%s%s", cfg.desktop, !strcmp(cfg.desktop, "hyprland") ? " (" : "",
                 !strcmp(cfg.desktop, "hyprland") ? cfg.style : "", !strcmp(cfg.desktop, "hyprland") ? " layout)" : "");
        char user[160];
        snprintf(user, sizeof user, "%s%s%s%s", cfg.username, *cfg.fullname ? " (" : "", cfg.fullname, *cfg.fullname ? ")" : "");
        const char *rows[][2] = {
            {"Disk", disk}, {"Filesystem", cfg.filesystem},
            {"Encryption", cfg.encrypt ? "on: a disk password at every start" : "off"}, {"Desktop", desk}, {"Accent", cfg.accent},
            {"Graphics", cfg.gpu}, {"Kernel", cfg.kernel}, {"Shell", cfg.shell}, {"User", user},
            {"Computer", cfg.hostname}, {"Root", *cfg.root_password ? "has a password" : "locked (use sudo)"},
            {"Keyboard", cfg.keyboard}, {"Language", cfg.locale}, {"Time zone", cfg.timezone},
            {"Extras", *extras ? extras : "none"}, {"Apps", *apps ? apps : "none"},
            {"VPN", !*cfg.vpn ? "none" : !strcmp(cfg.vpn, "mullvad") ? (cfg.vpn_autoconnect ? "Mullvad, connects at startup" : "Mullvad")
                    : cfg.vpn_file},
            {"Boot", !strcmp(sysval("efi"), "1") ? "UEFI" : "BIOS (legacy)"},
        };
        int y = MY;
        int rw = MW >= 110 ? MW - 64 : MW; /* wide: what happens next, on the right */
        y += wrap(y, MX, rw, 3, col(K_TEXT, K_BG),
                  "Check your choices. Press Esc to go back and change one. When you press Enter, Auxo asks once more, "
                  "then starts installing.") + 1;
        for (size_t i = 0; i < sizeof rows / sizeof *rows && y < MY + MH - 2; i++) {
            put(y, MX, col(K_DIM, K_BG), rows[i][0], 12);
            int danger = i == 0 && !strcmp(cfg.mode, "erase");
            y += wrap(y, MX + 13, rw - 13, 2, danger ? col(K_BRED, K_BG) | A_BOLD : col(K_WHITE, K_BG), rows[i][1]);
        }
        if (rw != MW) {
            int px = MX + rw + 4, pw = MW - rw - 4;
            frame(MY - 1, px - 1, MH + 1, pw + 2, col(K_DARK, K_BG), "What happens next", col(K_DIM, K_BG));
            const char *next[] = {
                "1. The disk is prepared and Auxo is copied onto it. This is the part that can't be undone.",
                "2. Your desktop, drivers and apps download and install. With a normal connection this takes 5 to 15 minutes.",
                "3. Auxo sets up your account, the boot menu and the login screen in your accent colour.",
                "4. When it says done, take out the USB stick and restart. You log in on the Auxo login screen with the "
                "password you picked.",
                "You can keep using this screen while it works; the progress and a log are shown the whole time."};
            int yy = MY + 1;
            for (size_t i = 0; i < sizeof next / sizeof *next && yy < MY + MH - 1; i++)
                yy += wrap(yy, px + 1, pw - 2, MY + MH - 1 - yy, col(i == 4 ? K_DIM : K_TEXT, K_BG), next[i]) + 1;
        }
        if (strcmp(sysval("online"), "1") && strcmp(cfg.desktop, "none"))
            wrap(y + 1, MX, MW, 2, col(K_WARN, K_BG), "Offline: you get a text console; run sudo auxo-tweak desktop later. Press W to connect now.");
        refresh();
        int k = key();
        if (k == 27) return -1;
        if (k == 'w' || k == 'W') wifi();
        if (k == '\n' || k == KEY_ENTER || k == '\r') {
            char q[300];
            if (!strcmp(cfg.mode, "erase"))
                snprintf(q, sizeof q, "Everything on %s is deleted. This can't be undone. Install Auxo now?", cfg.disk);
            else
                snprintf(q, sizeof q, "%s is formatted. Install Auxo now?", cfg.root_part);
            if (ask("Last chance", q, "Install", "Not yet", 1)) return 0;
        }
    }
}

static int done_page(void) {
    const char *opts[] = {"Reboot now", "Open a shell", "Power off"};
    int sel = 0;
    for (;;) {
        page("All done", "↑↓ move|Enter choose");
        int big = MW >= 70 && MH >= 18;
        if (big) axo_big(MY, MX + MW - AXO_W * 2 - 1, "happy", blink_now());
        else axo_small(MY, MX + MW - AXO_W - 1, "happy", blink_now());
        int tw = MW - (big ? AXO_W * 2 : AXO_W) - 4;
        put(MY, MX, col(K_OK, K_BG) | A_BOLD, "✓ Auxo is installed.", -1);
        int y = MY + 2;
        y += wrap(y, MX, tw, 3, col(K_WHITE, K_BG), "Take out the USB stick and reboot. I'll be on your new desktop to show you around.") + 1;
        y += wrap(y, MX, tw, 5, col(K_TEXT, K_BG), "First thing to try: open a terminal and type auxo-fetch. Then type axo, and I'll teach you the rest.") + 1;
        for (int i = 0; i < nnotes && y < MY + MH - 5; i++) y += wrap(y, MX, tw, 2, col(K_DIM, K_BG), notes[i]);
        y++;
        for (int i = 0; i < 3; i++) {
            int h = i == sel;
            attr_t a = h ? col(K_WHITE, K_DARK) | A_BOLD : col(K_TEXT, K_BG);
            if (h) fill(y + i, MX, 1, 30, a);
            if (h) put(y + i, MX, col(K_ACC, K_DARK) | A_BOLD, "▌", 1);
            putf(y + i, MX + 2, a, "%s", opts[i]);
        }
        refresh();
        int k = key();
        if (k == KEY_UP) sel = (sel + 2) % 3;
        if (k == KEY_DOWN) sel = (sel + 1) % 3;
        if (k == '\n' || k == KEY_ENTER || k == '\r') {
            if (sel == 1) { run_outside("echo 'Type exit to go back.'; ${SHELL:-/bin/sh} -l"); continue; }
            if (dry_run) return 0;
            endwin();
            if (linux_console) printf("\033]R");
            execlp(sel == 0 ? "reboot" : "poweroff", sel == 0 ? "reboot" : "poweroff", (char *)NULL);
            return 0;
        }
    }
}

static void cleanup(void) {
    endwin();
    if (linux_console) {
        printf("\033]R\033[0m\033[2J\033[H");
        fflush(stdout);
    }
}
static void on_signal(int s) {
    (void)s;
    cleanup();
    _exit(130);
}

int main(int argc, char **argv) {
    for (int i = 1; i < argc; i++) {
        if (!strcmp(argv[i], "--dry-run")) dry_run = 1;
        else if (!strcmp(argv[i], "--help") || !strcmp(argv[i], "-h")) {
            puts("auxo-tui [--dry-run]: the Auxo GNU/Linux text installer");
            return 0;
        }
    }
    const char *e = getenv("AUXO_ENGINE");
    if (e) snprintf(engine, sizeof engine, "%s", e);
    else {
        char self[480];
        ssize_t l = readlink("/proc/self/exe", self, sizeof self - 1);
        self[l > 0 ? l : 0] = 0;
        char *slash = strrchr(self, '/');
        if (slash) *slash = 0;
        snprintf(engine, sizeof engine, "%s/auxo-installer", self);
        if (access(engine, X_OK)) snprintf(engine, sizeof engine, "/usr/lib/auxo-installer/auxo-installer");
    }
    if (!dry_run && geteuid() != 0) {
        fprintf(stderr, "auxo-tui: run it as root (sudo auxo-installer), or try --dry-run\n");
        return 1;
    }
    if (!setlocale(LC_ALL, "") || !strstr(setlocale(LC_ALL, NULL), "UTF-8")) setlocale(LC_ALL, "C.UTF-8");
    const char *lp = getenv("AUXO_TUI_LOG");
    if (lp) tlog = fopen(lp, "w");
    const char *term = getenv("TERM");
    linux_console = term && !strncmp(term, "linux", 5);

    probe();
    defaults();
    setenv("ESCDELAY", "25", 1);
    signal(SIGINT, SIG_IGN); /* Ctrl+C must not leave a half-installed disk */
    signal(SIGTERM, on_signal);
    signal(SIGHUP, on_signal);
    console_palette();
    initscr();
    raw();
    noecho();
    keypad(stdscr, TRUE);
    curs_set(0);
    if (has_colors()) {
        start_color();
        colours256 = COLORS >= 256 && !linux_console;
    }
    layout();
    accent_moved(&(Item){.key = "blood"});

    const char *conf = getenv("AUXO_TUI_CONFIG");
    if (!conf) conf = "/tmp/auxo-install.json";
    for (;;) {
        cur_step = 0;
        say_override = mood_override = NULL;
        if (welcome() < 0) break;
        /* the live system's network often comes up a few seconds after the installer: look again */
        if (strcmp(sysval("online"), "1")) {
            erase();
            fill(0, 0, H, W, col(K_TEXT, K_BG));
            put(H / 2, (W - 26) / 2, col(K_ACC, K_BG) | A_BOLD, "Checking the connection…", -1);
            refresh();
            probe();
        }
        int s = 1;
        while (s >= 1 && s <= 13) {
            cur_step = s;
            int r = 0;
            switch (s) {
            case 1: r = choose("loc", "Language", "The language for menus, apps and dates. Start typing to search (for example: german, español, japan). You can add more languages later.", 2, 1, cfg.locale, sizeof cfg.locale, SEARCH, NULL); break;
            case 2:
                r = choose("kbd", "Keyboard", "Your keyboard layout. The console switches to it as soon as you pick it, so you can test it on the next pages (try the password boxes). Type to search, for example: german, french, dvorak.", 2, 1, cfg.keyboard, sizeof cfg.keyboard, SEARCH, keyboard_moved);
                if (r >= 0) {
                    for (int i = 0; i < nrecs; i++)
                        if (!strcmp(fld(&recs[i], 0), "kbd") && !strcmp(fld(&recs[i], 1), cfg.keyboard))
                            snprintf(cfg.keymap, sizeof cfg.keymap, "%s", fld(&recs[i], 3));
                    if (!dry_run) {
                        char cmd[96];
                        snprintf(cmd, sizeof cmd, "loadkeys -q '%s' >/dev/null 2>&1", cfg.keymap);
                        if (system(cmd)) { /* not every keymap exists: keep going */ }
                    }
                }
                break;
            case 3: r = choose("tz", "Time zone", "Where you are, for the clock. Type your city or the nearest big city (london, new_york, tokyo, berlin). The clock sets itself from the internet after the install.", 1, -1, cfg.timezone, sizeof cfg.timezone, SEARCH, NULL); break;
            case 4: r = disk_page(); break;
            case 5: r = desktop_page(); break;
            case 6: r = look_page(); break;
            case 7: r = graphics_page(); break;
            case 8: r = system_page(); break;
            case 9: r = apps_page(); break;
            case 10: r = vpn_page(); break;
            case 11: r = account(); break;
            case 12: r = review_page(); break;
            case 13: r = 0; break;
            }
            s += r < 0 ? -1 : 1;
        }
        if (s < 1) continue; /* back to the welcome screen */
        cur_step = 13;
        if (write_config(conf) != 0) {
            ask("Install", "Couldn't write the answers to /tmp. Is the live system's /tmp full?", "OK", "Back", 1);
            continue;
        }
        say_override = NULL;
        int ok = install(conf) == 0;
        if (!dry_run) unlink(conf); /* passwords */
        if (ok) {
            cur_step = NSTEPS - 1;
            say_override = "All done! Reboot, take out the USB, and I'll see you on your new desktop.";
            done_page();
            break;
        }
        say_override = "Oops. That didn't work. The log has the details; nothing is lost on the USB.";
        mood_override = "oops";
        for (;;) {
            install_screen(0, 1);
            int k = key();
            if (k == '\n' || k == KEY_ENTER || k == '\r' || k == 27) break;
            if (k == 'l' || k == 'L') run_outside("less /tmp/auxo-install.log 2>/dev/null || tail -n 80 /tmp/auxo-install.log; true");
            if (k == 's' || k == 'S') run_outside("echo 'Type exit to go back.'; ${SHELL:-/bin/sh} -l");
        }
    }
    cleanup();
    return 0;
}
