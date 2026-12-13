// Essai du principe : « prévoir l'image suivante » par le tapis roulant et Belnap, contre tout recalculer.
// Une scène : un relief (une marche de rayons, coûteuse) et une boule qui bouge ; la caméra avance et tourne un peu.
// Trois façons de faire chaque image :
//   tout   : chaque pixel recalculé (la vérité) ;
//   tapis  : l'image d'avant reprojetée par la profondeur (le monde ne bouge pas, le repère avance) ; chaque pixel a un
//            état de Belnap : vrai (reprojeté, sûr), inconnu (rien ne tombe dessus : la bande neuve, un trou), variable
//            (deux points s'y contredisent en profondeur, ou la boule y était / y est) ; seuls inconnu et variable sont
//            recalculés ; plus un rafraîchissement progressif : chaque image, une part des pixels vrais les plus vieux ;
//   budget : comme tapis, mais au plus B % de pixels recalculés par image (le reste attend l'image suivante).
// Mesures : pixels recalculés par image, temps, et l'écart à la vérité (pixels faux, PSNR).
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>

#define W 320
#define H 180
#define NIMG 90

typedef struct { float x, y, z; } v3;
static v3 add(v3 a, v3 b) { return (v3){a.x + b.x, a.y + b.y, a.z + b.z}; }
static v3 sub(v3 a, v3 b) { return (v3){a.x - b.x, a.y - b.y, a.z - b.z}; }
static v3 mul(v3 a, float s) { return (v3){a.x * s, a.y * s, a.z * s}; }
static float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static v3 nrm(v3 a) { float l = sqrtf(dot(a, a)); return mul(a, 1.0f / l); }
static v3 cross(v3 a, v3 b) { return (v3){a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }

static float hauteur(float x, float z) {
    return 2.2f * sinf(x * 0.21f) * cosf(z * 0.17f) + 1.1f * sinf(x * 0.53f + z * 0.41f)
         + 0.45f * sinf(x * 1.3f - z * 1.1f) + 0.2f * cosf(x * 2.7f + z * 2.3f);
}

typedef struct { v3 o, f, r, u; } Cam;
static Cam camera(int k) {
    float t = k * 0.12f;
    Cam c;
    c.o = (v3){t * 0.35f, 5.5f, t};
    float ang = 0.15f * sinf(k * 0.03f);
    c.f = nrm((v3){sinf(ang), -0.28f, cosf(ang)});
    c.r = nrm(cross((v3){0, 1, 0}, c.f));
    c.u = cross(c.f, c.r);
    return c;
}
static v3 boule(int k) { return (v3){k * 0.042f + 1.5f * sinf(k * 0.09f), 3.2f, k * 0.12f + 9.0f}; }
#define RB 0.9f

// un rayon : la couleur (gris, 0..255), la profondeur, et 1 s'il a touché la boule
static v3 dernier_p;
static float tracer(Cam c, int k, int px, int py, float *prof, int *sur_boule) {
    float sx = (px + 0.5f) / W * 2 - 1, sy = 1 - (py + 0.5f) / H * 2;
    v3 d = nrm(add(c.f, add(mul(c.r, sx * 1.0f), mul(c.u, sy * (float)H / W))));
    v3 b = boule(k);
    v3 oc = sub(c.o, b);
    float bb = dot(oc, d), cc = dot(oc, oc) - RB * RB, disc = bb * bb - cc, tb = 1e9f;
    if (disc > 0) { tb = -bb - sqrtf(disc); if (tb < 0) tb = 1e9f; }
    v3 soleil = nrm((v3){0.4f, 0.8f, -0.3f});
    float t = 0.2f, dt = 0.05f;
    for (int i = 0; i < 600 && t < 60 && t < tb; i++) {
        v3 p = add(c.o, mul(d, t));
        if (p.y > 4.0f && d.y >= 0) break;            // au-dessus du plus haut relief, et il monte : le ciel
        float h = hauteur(p.x, p.z);
        if (p.y < h) {
            float e = 0.01f;
            v3 n = nrm((v3){hauteur(p.x - e, p.z) - hauteur(p.x + e, p.z), 2 * e, hauteur(p.x, p.z - e) - hauteur(p.x, p.z + e)});
            float l = fmaxf(0, dot(n, soleil));
            *prof = t; *sur_boule = 0; dernier_p = p;
            return 30 + 200 * l * (0.6f + 0.4f * (0.5f + 0.5f * sinf(p.y * 3)));
        }
        t += dt; dt *= 1.012f;
    }
    if (tb < 1e8f) {
        v3 p = add(c.o, mul(d, tb)), n = nrm(sub(p, b));
        *prof = tb; *sur_boule = 1; dernier_p = p;
        return 40 + 210 * fmaxf(0, dot(n, soleil));
    }
    *prof = 1e9f; *sur_boule = 0;
    return 200 - 80 * sy;   // le ciel : il ne dépend que de la direction
}

static double maintenant(void) { struct timespec s; clock_gettime(CLOCK_MONOTONIC, &s); return s.tv_sec + s.tv_nsec * 1e-9; }

// le point du monde vu par le pixel (px, py) à la profondeur t, projeté dans la caméra c2 -> pixel (et sa profondeur)
static int projeter(v3 p, Cam c2, int *qx, int *qy, float *t2) {
    v3 q = sub(p, c2.o);
    float z = dot(q, c2.f);
    if (z <= 0.01f) return 0;
    float ux = dot(q, c2.r) / z, uy = dot(q, c2.u) / z / ((float)H / W);
    int x = (int)floorf((ux + 1) * 0.5f * W), y = (int)floorf((1 - uy) * 0.5f * H);
    if (x < 0 || y < 0 || x >= W || y >= H) return 0;
    *qx = x; *qy = y; *t2 = sqrtf(dot(q, q));
    return 1;
}

enum { INCONNU = 0, FAUX = 1, VRAI = 2, VARIABLE = 3 };

int main(int argc, char **argv) {
    float budget = argc > 1 ? atof(argv[1]) : 1.0f;      // la part au plus recalculée par image (1 : sans limite)
    float rafraichir = argc > 2 ? atof(argv[2]) : 0.02f; // la part des pixels vrais les plus vieux refaite chaque image
    int N = W * H;
    float *vrai_c = malloc(N * 4), *vrai_p = malloc(N * 4);
    float *col = malloc(N * 4), *prof = malloc(N * 4), *ncol = malloc(N * 4), *nprof = malloc(N * 4);
    v3 *pts = malloc(N * sizeof(v3)), *npts = malloc(N * sizeof(v3));
    int *age = calloc(N, 4), *nage = malloc(N * 4), *boul = calloc(N, 4), *nboul = malloc(N * 4);
    unsigned char *etat = malloc(N);
    double t_tout = 0, t_tapis = 0, refaits = 0, faux_tot = 0, se_tot = 0;
    long n_mesures = 0;
    int dir = argc > 3;
    for (int k = 0; k < NIMG; k++) {
        Cam c = camera(k);
        // la vérité : tout recalculer
        double t0 = maintenant();
        for (int i = 0; i < N; i++) { int sb; vrai_c[i] = tracer(c, k, i % W, i / W, &vrai_p[i], &sb); }
        double t1 = maintenant();
        t_tout += t1 - t0;
        // le tapis
        double t2 = maintenant();
        int calcules = 0;
        if (k == 0) {
            for (int i = 0; i < N; i++) { int sb; col[i] = tracer(c, k, i % W, i / W, &prof[i], &sb); boul[i] = sb; age[i] = 0; pts[i] = dernier_p; }
            calcules = N;
        } else {
            memset(etat, INCONNU, N);
            for (int i = 0; i < N; i++) nprof[i] = 1e30f;
            // la reprojection : chaque pixel d'avant tombe sur un pixel neuf ; deux qui s'y disputent en profondeur
            // (plus de 3 %) : le plus proche gagne, et le pixel est variable (un bord, ce qui se découvre)
            for (int i = 0; i < N; i++) {
                if (prof[i] > 1e8f) continue;                 // le ciel : refait d'après la direction (presque rien)
                int qx, qy; float t2_;
                if (boul[i]) continue;                        // la boule bouge : son ancienne place ne vaut rien
                if (!projeter(pts[i], c, &qx, &qy, &t2_)) continue;
                int j = qy * W + qx;
                // un point d'une région qui change vite (la couleur saute de plus de SEUIL avec un voisin) : sa
                // reprojection n'est pas sûre au demi-pixel près : variable
                if (getenv("SEUIL")) {
                    int x = i % W, y = i / W; float sl = atof(getenv("SEUIL"));
                    float g = 0;
                    if (x + 1 < W) g = fmaxf(g, fabsf(col[i] - col[i + 1]));
                    if (x > 0) g = fmaxf(g, fabsf(col[i] - col[i - 1]));
                    if (y + 1 < H) g = fmaxf(g, fabsf(col[i] - col[i + W]));
                    if (y > 0) g = fmaxf(g, fabsf(col[i] - col[i - W]));
                    if (g > sl) { etat[j] = VARIABLE; nprof[j] = t2_; ncol[j] = col[i]; npts[j] = pts[i]; continue; }
                }
                if (etat[j] == INCONNU) { etat[j] = VRAI; nprof[j] = t2_; ncol[j] = col[i]; nage[j] = age[i] + 1; npts[j] = pts[i]; }
                else if (fabsf(t2_ - nprof[j]) > 0.03f * fminf(t2_, nprof[j])) {
                    etat[j] = VARIABLE;
                    if (t2_ < nprof[j]) { nprof[j] = t2_; ncol[j] = col[i]; nage[j] = age[i] + 1; npts[j] = pts[i]; }
                }
            }
            // un trou (inconnu) entouré de quatre voisins vrais qui s'accordent en profondeur (3 %) : vrai par voisinage
            // (la moyenne des quatre) ; sinon il reste inconnu (à recalculer)
            if (getenv("VOISINS")) {
                for (int y = 1; y < H - 1; y++) for (int x = 1; x < W - 1; x++) {
                    int i = y * W + x;
                    if (etat[i] != INCONNU) continue;
                    int a1 = i - 1, a2 = i + 1, a3 = i - W, a4 = i + W;
                    if (etat[a1] != VRAI || etat[a2] != VRAI || etat[a3] != VRAI || etat[a4] != VRAI) continue;
                    float pmin = fminf(fminf(nprof[a1], nprof[a2]), fminf(nprof[a3], nprof[a4]));
                    float pmax = fmaxf(fmaxf(nprof[a1], nprof[a2]), fmaxf(nprof[a3], nprof[a4]));
                    if (pmax - pmin > 0.03f * pmin) continue;
                    ncol[i] = 0.25f * (ncol[a1] + ncol[a2] + ncol[a3] + ncol[a4]);
                    nprof[i] = 0.25f * (nprof[a1] + nprof[a2] + nprof[a3] + nprof[a4]);
                    npts[i] = npts[a1]; nage[i] = 500; etat[i] = VRAI;
                }
            }
            // la boule, là où elle était et là où elle est : variable (sa boîte à l'écran, élargie)
            for (int kk = k - 1; kk <= k; kk++) {
                v3 b = boule(kk);
                v3 q = sub(b, c.o);
                float z = dot(q, c.f);
                if (z > 0.1f) {
                    float ux = dot(q, c.r) / z, uy = dot(q, c.u) / z / ((float)H / W), rr = (RB * 1.3f) / z;
                    int x0 = (int)((ux - rr + 1) * 0.5f * W) - 2, x1 = (int)((ux + rr + 1) * 0.5f * W) + 2;
                    int y0 = (int)((1 - uy - rr * W / H) * 0.5f * H) - 2, y1 = (int)((1 - uy + rr * W / H) * 0.5f * H) + 2;
                    for (int y = y0 < 0 ? 0 : y0; y <= y1 && y < H; y++)
                        for (int x = x0 < 0 ? 0 : x0; x <= x1 && x < W; x++) etat[y * W + x] = VARIABLE;
                }
            }
            if (getenv("STATS") && k % 30 == 0) {
                int ni = 0, nv = 0, nc = 0;
                for (int i = 0; i < N; i++) { if (etat[i] == INCONNU) ni++; if (etat[i] == VARIABLE) nv++; }
                for (int i = 0; i < N; i++) if (vrai_p[i] > 1e8f) nc++;
                printf("image %d : inconnu %.1f %% (le ciel %.1f %%), variable %.1f %%\n", k, 100.0*ni/N, 100.0*nc/N, 100.0*nv/N);
            }
            // ce qui sera refait : inconnu et variable d'abord, puis les vrais les plus vieux (le rafraîchissement)
            int max = budget >= 1 ? N : (int)(budget * N);
            int refait_vieux = (int)(rafraichir * N);
            int age_seuil = 1 << 30;
            if (refait_vieux > 0) {                          // le seuil d'âge qui donne à peu près la part voulue
                static int hist[4096]; memset(hist, 0, sizeof hist);
                for (int i = 0; i < N; i++) if (etat[i] == VRAI) hist[nage[i] < 4095 ? nage[i] : 4095]++;
                int cum = 0; for (int a = 4095; a >= 0; a--) { cum += hist[a]; if (cum >= refait_vieux) { age_seuil = a; break; } }
            }
            int vieux_faits = 0;
            for (int pass = 0; pass < 2; pass++)
                for (int i = 0; i < N && calcules < max; i++) {
                    int faire = pass == 0 ? (etat[i] != VRAI) : (etat[i] == VRAI && nage[i] >= age_seuil && vieux_faits < refait_vieux);
                    if (!faire) continue;
                    if (pass == 1) vieux_faits++;
                    int sb; ncol[i] = tracer(c, k, i % W, i / W, &nprof[i], &sb); nboul[i] = sb; nage[i] = 0; npts[i] = dernier_p;
                    if (etat[i] != VRAI) etat[i] = FAUX;        // marqué « fait » (faux : plus à refaire)
                    else nage[i] = 0;
                    calcules++;
                }
            // ce qui n'a pas pu être fait (le budget) garde la vieille valeur reprojetée, ou le ciel
            for (int i = 0; i < N; i++) {
                if (etat[i] == VRAI || etat[i] == FAUX) { col[i] = ncol[i]; prof[i] = nprof[i]; boul[i] = etat[i] == FAUX ? nboul[i] : 0; age[i] = nage[i]; pts[i] = npts[i]; }
                else if (etat[i] == VARIABLE) { if (nprof[i] < 1e29f) { col[i] = ncol[i]; prof[i] = nprof[i]; pts[i] = npts[i]; } boul[i] = 0; age[i] = 999; }
                else { int j = i > 0 ? i - 1 : 0; col[i] = col[j]; prof[i] = prof[j]; pts[i] = pts[j]; boul[i] = 0; age[i] = 999; }   // pas fait : le voisin, en attendant
            }
        }
        double t3 = maintenant();
        t_tapis += t3 - t2;
        refaits += calcules;
        // l'écart à la vérité
        int faux = 0; double se = 0;
        for (int i = 0; i < N; i++) { float e = col[i] - vrai_c[i]; se += e * e; if (fabsf(e) > 8) faux++; }
        faux_tot += faux; se_tot += se / N; n_mesures++;
        if (dir && k % 20 == 0) printf("image %3d : recalculés %5.1f %%, pixels faux %5.2f %%\n", k, 100.0 * calcules / N, 100.0 * faux / N);
    }
    double mse = se_tot / n_mesures;
    printf("budget %4.0f %%, rafraîchir %4.1f %% : recalculés %5.1f %% des pixels par image ; temps %5.1f ms par image "
           "(tout recalculer : %5.1f ms) ; pixels faux %5.2f %% ; PSNR %5.1f dB\n",
           budget * 100, rafraichir * 100, 100.0 * refaits / ((double)N * NIMG), 1e3 * t_tapis / NIMG, 1e3 * t_tout / NIMG,
           100.0 * faux_tot / ((double)N * NIMG), mse > 0 ? 10 * log10(255.0 * 255.0 / mse) : 99.0);
    return 0;
}
