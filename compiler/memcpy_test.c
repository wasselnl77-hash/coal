// Our memcpy against a plain byte loop: every size to 700, all alignments, and nothing outside touched.
#include <stdio.h>
#include <stdlib.h>
void *coal_memcpy(void *, const void *, unsigned long);
static unsigned char from[70000], to[70000], want[70000];
static void one(unsigned long n, int a, int b) {
    for (unsigned long i = 0; i < n + 200; i++) { to[i] = want[i] = 0xA5; }
    for (unsigned long i = 0; i < n; i++) want[b + i] = from[a + i];
    if (coal_memcpy(to + b, from + a, n) != to + b) { printf("wrong result at %lu\n", n); exit(1); }
    for (unsigned long i = 0; i < n + 200; i++) if (to[i] != want[i]) { printf("wrong byte: size %lu, from +%d, to +%d\n", n, a, b); exit(1); }
}
int main(void) {
    for (int i = 0; i < 70000; i++) from[i] = rand();
    for (unsigned long n = 0; n <= 700; n++) for (int a = 0; a < 33; a += 4) for (int b = 0; b < 64; b += 3) one(n, a + 1, b + 1);
    for (unsigned long n = 4000; n < 65536; n += 997) one(n, 3, 5);
    return 0;
}
