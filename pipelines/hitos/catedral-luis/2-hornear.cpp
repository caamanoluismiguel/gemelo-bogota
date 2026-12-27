// Paso 2: quita las caras que nadie puede ver y calcula la sombra de los rincones.
//
//   g++ -O3 -march=native -o hornear 2-hornear.cpp -lpthread
//   ./hornear carpeta nivel          escribe nivel.sal (triángulos con sombra por vértice)
//   ./hornear carpeta nivel foto ex ey ez tx ty tz ancho alto archivo.ppm    una vista de prueba
//
// Una cara se queda si, desde alguno de sus puntos y por cualquiera de sus dos lados, un rayo que
// no baja llega a 130 m sin chocar: el mapa siempre se mira desde arriba.
#include <cstdio>
#include <cstdlib>
#include <cmath>
#include <vector>
#include <string>
#include <algorithm>
#include <thread>
#include <map>
#include <unordered_map>
#include <fstream>
#include <sstream>
#include <functional>
using namespace std;
struct V { float x, y, z; };
static V operator+(V a, V b) { return {a.x + b.x, a.y + b.y, a.z + b.z}; }
static V operator-(V a, V b) { return {a.x - b.x, a.y - b.y, a.z - b.z}; }
static V operator*(V a, float k) { return {a.x * k, a.y * k, a.z * k}; }
static float dot(V a, V b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static V cruz(V a, V b) { return {a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x}; }
static float largo(V a) { return sqrt(dot(a, a)); }
static V uni(V a) { float l = largo(a); return l > 0 ? a * (1 / l) : V{0, 1, 0}; }
static float eje(V a, int k) { return k == 0 ? a.x : k == 1 ? a.y : a.z; }

vector<V> T;            // 3 por triángulo
vector<int> orden;
struct Nodo { V lo, hi; int ini, n, der; };
vector<Nodo> N;
int armar(int a, int b) {
  int yo = N.size(); N.push_back({});
  V lo{1e9, 1e9, 1e9}, hi{-1e9, -1e9, -1e9}, cl = lo, ch = hi;
  for (int i = a; i < b; i++) { int t = orden[i]; V c = (T[3 * t] + T[3 * t + 1] + T[3 * t + 2]) * (1 / 3.f);
    for (int k = 0; k < 3; k++) { V p = T[3 * t + k]; lo = {min(lo.x, p.x), min(lo.y, p.y), min(lo.z, p.z)}; hi = {max(hi.x, p.x), max(hi.y, p.y), max(hi.z, p.z)}; }
    cl = {min(cl.x, c.x), min(cl.y, c.y), min(cl.z, c.z)}; ch = {max(ch.x, c.x), max(ch.y, c.y), max(ch.z, c.z)}; }
  N[yo].lo = lo; N[yo].hi = hi; N[yo].ini = a; N[yo].n = b - a; N[yo].der = 0;
  if (b - a <= 4) return yo;
  V d = ch - cl; int e = d.x > d.y ? (d.x > d.z ? 0 : 2) : (d.y > d.z ? 1 : 2);
  int m = (a + b) / 2;
  nth_element(orden.begin() + a, orden.begin() + m, orden.begin() + b, [&](int p, int q) { return eje(T[3 * p], e) + eje(T[3 * p + 1], e) + eje(T[3 * p + 2], e) < eje(T[3 * q], e) + eje(T[3 * q + 1], e) + eje(T[3 * q + 2], e); });
  N[yo].n = 0; armar(a, m); int r = armar(m, b); N[yo].der = r; return yo;
}
// Distancia al primer choque, o -1. cual: triángulo.
float rayo(V o, V d, float maxd, int *cual = nullptr) {
  V inv{1 / (fabs(d.x) < 1e-9f ? 1e-9f : d.x), 1 / (fabs(d.y) < 1e-9f ? 1e-9f : d.y), 1 / (fabs(d.z) < 1e-9f ? 1e-9f : d.z)};
  int pila[64], s = 0; pila[s++] = 0; float mejor = maxd; bool hay = false;
  while (s) {
    Nodo &n = N[pila[--s]];
    float a = (n.lo.x - o.x) * inv.x, b = (n.hi.x - o.x) * inv.x, t0 = min(a, b), t1 = max(a, b);
    a = (n.lo.y - o.y) * inv.y; b = (n.hi.y - o.y) * inv.y; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b));
    a = (n.lo.z - o.z) * inv.z; b = (n.hi.z - o.z) * inv.z; t0 = max(t0, min(a, b)); t1 = min(t1, max(a, b));
    if (t1 < max(t0, 0.f) || t0 > mejor) continue;
    if (n.n) { for (int i = n.ini; i < n.ini + n.n; i++) { int t = orden[i]; V p = T[3 * t], u = T[3 * t + 1] - p, v = T[3 * t + 2] - p, h = cruz(d, v); float q = dot(u, h);
        if (fabs(q) < 1e-12f) continue; float f = 1 / q; V w = o - p; float x = f * dot(w, h); if (x < 0 || x > 1) continue; V g = cruz(w, u); float y = f * dot(d, g); if (y < 0 || x + y > 1) continue;
        float r = f * dot(v, g); if (r > 1e-4f && r < mejor) { mejor = r; hay = true; if (cual) *cual = t; else return r; } } }
    else { pila[s++] = n.der; pila[s++] = int(&n - &N[0]) + 1; }
  }
  return hay ? mejor : -1;
}
static float azar(unsigned &s) { s ^= s << 13; s ^= s >> 17; s ^= s << 5; return (s & 0xffffff) / float(0x1000000); }
static V coseno(V n, unsigned &s) {
  float a = 6.2831853f * azar(s), r = sqrt(azar(s)), z = sqrt(max(0.f, 1 - r * r));
  V t = uni(fabs(n.y) < .9f ? cruz(n, {0, 1, 0}) : cruz(n, {1, 0, 0})), b = cruz(n, t);
  return t * (r * cos(a)) + b * (r * sin(a)) + n * z;
}
void repartir(int n, function<void(int)> f) { vector<thread> h; int k = max(1u, thread::hardware_concurrency()); for (int i = 0; i < k; i++) h.emplace_back([=] { for (int j = i; j < n; j += k) f(j); }); for (auto &x : h) x.join(); }

int main(int c, char **v) {
  string dir = v[1], nivel = v[2]; bool foto = c > 3;
  vector<string> hitos; vector<int> hT, mT;
  { ifstream f(dir + "/" + nivel + ".txt"); string l; while (getline(f, l)) { stringstream s(l); string h; int m, n; s >> h >> m >> n; int i = find(hitos.begin(), hitos.end(), h) - hitos.begin(); if (i == (int)hitos.size()) hitos.push_back(h); while (n--) hT.push_back(i), mT.push_back(m); } }
  int nt = hT.size(); T.resize(nt * 3); { FILE *f = fopen((dir + "/" + nivel + ".f32").c_str(), "rb"); if (fread(T.data(), 12, nt * 3, f) != size_t(nt * 3)) return 1; fclose(f); }
  // Zócalo: el relieve de la plaza cae unos 3 m. Donde un muro toca el piso se le suma un faldón que
  // baja, sin mover sus vértices (moverlos tapaba las puertas).
  for (int t = 0, n0 = nt; t < n0; t++) {
    const string &h = hitos[hT[t]]; if (h == "plaza-bolivar") continue;
    V n = uni(cruz(T[3 * t + 1] - T[3 * t], T[3 * t + 2] - T[3 * t])); if (fabs(n.y) > .5f) continue;
    float pie = h == "monumento-bolivar" ? -2 : -6;
    for (int k = 0; k < 3; k++) { V a = T[3 * t + k], b = T[3 * t + (k + 1) % 3]; if (a.y > .09f || b.y > .09f || largo(b - a) < .15f) continue;
      V a2 = a, b2 = b; a2.y = b2.y = pie; for (V q : {b, a, a2, b, a2, b2}) T.push_back(q); for (int r = 0; r < 2; r++) hT.push_back(hT[t]), mT.push_back(mT[t]), nt++; }
  }
  for (int i = 0; i < nt; i++) orden.push_back(i);
  armar(0, nt);
  if (foto) {
    V o{(float)atof(v[4]), (float)atof(v[5]), (float)atof(v[6])}, a{(float)atof(v[7]), (float)atof(v[8]), (float)atof(v[9])}; int W = atoi(v[10]), H = atoi(v[11]);
    float P[64][3]; { ifstream f(dir + "/paleta.txt"); int i; float r, g, b; while (f >> i >> r >> g >> b) P[i][0] = r, P[i][1] = g, P[i][2] = b; }
    V d = uni(a - o), der = uni(cruz(d, {0, 1, 0})), arr = cruz(der, d), sol = uni({0.35f, 0.42f, 0.8f}); vector<unsigned char> I(W * H * 3);
    repartir(H, [&](int j) { for (int i = 0; i < W; i++) { float x = ((i + .5f) / W * 2 - 1) * .3333f * W / H, y = (1 - (j + .5f) / H * 2) * .3333f; V r = uni(d + der * x + arr * y); int t = -1; float q = rayo(o, r, 2000, &t); float col[3] = {150, 185, 215};
        float piso = r.y < 0 ? -o.y / r.y : -1; if (piso > 0 && (q < 0 || piso < q)) { V p = o + r * piso; float s = rayo(p + V{0, .02f, 0}, sol, 300) > 0 ? .5f : 1; for (int k = 0; k < 3; k++) col[k] = 150 * s; }
        else if (q > 0) { V n = uni(cruz(T[3 * t + 1] - T[3 * t], T[3 * t + 2] - T[3 * t])); if (dot(n, r) > 0) n = n * -1; V p = o + r * q + n * .01f; float s = max(0.f, dot(n, sol)); if (s > 0 && rayo(p, sol, 300) > 0) s = 0; unsigned z = 77 + i * 7919 + j * 104729; float ao = 0; for (int k = 0; k < 12; k++) ao += rayo(p, coseno(n, z), 6) < 0; ao /= 12; for (int k = 0; k < 3; k++) col[k] = min(255.f, P[mT[t]][k] * (.5f * ao + .62f * s)); }
        for (int k = 0; k < 3; k++) I[(j * W + i) * 3 + k] = col[k]; } });
    FILE *f = fopen(v[12], "wb"); fprintf(f, "P6\n%d %d\n255\n", W, H); fwrite(I.data(), 1, I.size(), f); fclose(f); return 0;
  }
  vector<char> ve(nt, 0);
  repartir(nt, [&](int t) {
    V a = T[3 * t], b = T[3 * t + 1], q = T[3 * t + 2], n = uni(cruz(b - a, q - a)), m = (a + b + q) * (1 / 3.f); unsigned s = 9176 + t * 2654435761u;
    float area = largo(cruz(b - a, q - a)) / 2; int rayos = area > 4 ? 260 : area > .3f ? 130 : 80;
    for (int k = 0; k < rayos && !ve[t]; k++) { float x = azar(s), y = azar(s); if (x + y > 1) x = 1 - x, y = 1 - y; V p = a + (b - a) * x + (q - a) * y; p = p + (m - p) * .03f; V w = k & 1 ? n * -1 : n; V d = coseno(w, s); if (d.y < -.04f) continue; if (p.y < -.5f) { ve[t] = 1; break; } if (rayo(p + w * .004f, d, 130) < 0) ve[t] = 1; }
  });
  // Normales por vértice: juntas las caras vecinas que doblan menos de 35°, y sombra de rincón a 4 m.
  vector<int> qued; for (int t = 0; t < nt; t++) if (ve[t]) qued.push_back(t);
  auto clave = [&](V p, int h) { return (long long)llround(p.x * 1000) * 73856093LL ^ (long long)llround(p.y * 1000) * 19349663LL ^ (long long)llround(p.z * 1000) * 83492791LL ^ (long long)h * 1000003LL; };
  unordered_map<long long, vector<int>> en; for (int t : qued) for (int k = 0; k < 3; k++) en[clave(T[3 * t + k], mT[t])].push_back(t);
  FILE *f = fopen((dir + "/" + nivel + ".sal").c_str(), "wb"); vector<float> S(qued.size() * 3 * 8);
  repartir(qued.size(), [&](int i) { int t = qued[i]; V n = cruz(T[3 * t + 1] - T[3 * t], T[3 * t + 2] - T[3 * t]), nu = uni(n), m = (T[3 * t] + T[3 * t + 1] + T[3 * t + 2]) * (1 / 3.f);
    for (int k = 0; k < 3; k++) { V p = T[3 * t + k], s{0, 0, 0}; for (int o : en[clave(p, mT[t])]) { V g = cruz(T[3 * o + 1] - T[3 * o], T[3 * o + 2] - T[3 * o]); if (dot(uni(g), nu) > .82f) s = s + g; } s = uni(s);
      unsigned z = 1234567 + (unsigned)clave(p, 0) * 31; float lm = max(.01f, largo(m - p)), f0 = min(.35f, .08f / lm), f1 = max(f0, min(.6f, lm * .25f)); float ao = 0;   // en un muro grande la esquina cae detrás de una pilastra: se mira a lo largo de la cara
      const int R = 96; for (int r = 0; r < R; r++) { V d = coseno(s, z); if (dot(d, nu) < 0) { ao += .5f; continue; } V q = p + (m - p) * (f0 + (f1 - f0) * (r + .5f) / R) + nu * .012f; float h = rayo(q, d, 4); ao += h < 0 ? 1 : (h / 4) * .7f; }
      float *u = &S[(i * 3 + k) * 8]; u[0] = p.x; u[1] = p.y; u[2] = p.z; u[3] = s.x; u[4] = s.y; u[5] = s.z; ao /= R; { float l = max(largo(T[3 * t + 1] - T[3 * t]), max(largo(T[3 * t + 2] - T[3 * t + 1]), largo(T[3 * t] - T[3 * t + 2]))), w = min(1.f, max(0.f, (l - 2) / 4)); ao = ao * (1 - w) + max(ao, .85f) * w; }   // en una cara larga la sombra de una esquina se estira: raya
      u[6] = ao; u[7] = hT[t] * 100 + mT[t]; } });
  fwrite(S.data(), 4, S.size(), f); fclose(f); ofstream(dir + "/hitos.txt") << [&] { string r; for (auto &h : hitos) r += h + "\n"; return r; }();
  map<int, int> cu; for (int t : qued) cu[hT[t]]++; printf("%s: %d de %d\n", nivel.c_str(), (int)qued.size(), nt); for (auto &x : cu) printf("  %s %d\n", hitos[x.first].c_str(), x.second);
}
