/* A pretend Mac: loads a Mach-O program the way Apple's kernel does (osfmk and bsd/kern/mach_loader.c), runs it right here,
   and answers what it asks Mach and Unix. It refuses everything that a real one would refuse as far as is known.
   cc -O1 tests/mac.c -o mac && ./mac PROGRAM [ARGS...] */
#define _GNU_SOURCE
#include <errno.h>
#include <fcntl.h>
#include <linux/audit.h>
#include <linux/filter.h>
#include <linux/seccomp.h>
#include <poll.h>
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/mman.h>
#include <sys/prctl.h>
#include <sys/random.h>
#include <sys/stat.h>
#include <sys/syscall.h>
#include <sys/time.h>
#include <time.h>
#include <ucontext.h>
#include <unistd.h>

#define NO(...) do { fprintf(stderr, "mac: " __VA_ARGS__); fputc('\n', stderr); _exit(99); } while (0)
typedef struct Msg { struct Msg *next; uint32_t size; char b[]; } Msg;
static struct { int used; Msg *first; } ports[64];
static uint64_t now(void) { struct timespec t; clock_gettime(CLOCK_MONOTONIC, &t); return t.tv_sec * 1000000000ull + t.tv_nsec; }

static int64_t mach_msg(char *m, uint64_t how, uint64_t send, uint64_t room, uint64_t box, uint64_t ms) {
    uint32_t *h = (uint32_t *)m;
    if (how & 1) {
        uint32_t right = h[0] & 0x1F, to = h[2];
        if (send < 24 || send % 4 || h[1] != send) return 0x10000008; /* MACH_SEND_MSG_TOO_SMALL or crooked */
        if (to < 0x1000 || to >= 0x1040 || !ports[to - 0x1000].used) return 0x10000003;
        if (right != 20 && right != 19) return 0x10000007;
        Msg *n = malloc(sizeof *n + send); n->next = 0; n->size = send; memcpy(n->b, m, send);
        Msg **p = &ports[to - 0x1000].first; while (*p) p = &(*p)->next; *p = n;
    }
    if (how & 2) {
        if (box < 0x1000 || box >= 0x1040 || !ports[box - 0x1000].used) return 0x10004002;
        Msg *n = ports[box - 0x1000].first;
        if (!n) { if (how & 0x100) { usleep(ms * 1000); return 0x10004003; } NO("it waits forever for a message"); }
        if (n->size + 8 > room) return 0x10004004;
        ports[box - 0x1000].first = n->next;
        memcpy(m, n->b, n->size);
        h[0] = 17 << 8; h[2] = 0; h[3] = box;
        uint32_t trailer[2] = {0, 8}; memcpy(m + n->size, trailer, 8); free(n);
    }
    return 0;
}

static void asked(int sig, siginfo_t *info, void *ctx) {
    greg_t *r = ((ucontext_t *)ctx)->uc_mcontext.gregs;
    uint64_t n = r[REG_RAX], a = r[REG_RDI], b = r[REG_RSI], c = r[REG_RDX], d = r[REG_R10], e = r[REG_R8], f = r[REG_R9];
    int64_t x = -1; errno = 0;
    (void)sig; (void)info;
    /* A real kernel leaves nothing in these */
    r[REG_RCX] = 0xDEAD; r[REG_R11] = 0xBEEF;
    if (n >> 24 == 1) {
        switch (n & 0xFFFFFF) {
        case 10: { void *p = mmap(0, c, 3, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); if (d != 1 || a != 0x203) NO("vm_allocate"); *(uint64_t *)b = (uint64_t)p; x = p == MAP_FAILED ? 3 : 0; break; }
        case 12: x = munmap((void *)b, c) ? 1 : 0; break;
        case 16: { int k = 0; while (ports[k].used) k++; if (a != 0x203 || b != 1) { x = 4; break; } ports[k].used = 1; *(uint32_t *)c = 0x1000 + k; x = 0; break; }
        case 19: if (a != 0x203 || c != 1 || (int64_t)d != -1) { x = 4; break; } ports[b - 0x1000].used = 0; x = 0; break;
        case 27: x = 0x307; break;
        case 28: x = 0x203; break;
        case 29: x = 0x40B; break;
        case 31: x = mach_msg((char *)a, b, c, d, e, f); break;
        case 90: while (now() < a) usleep(200); x = 0; break;
        default: NO("nobody knows the trap %lu", n & 0xFFFFFF);
        }
        r[REG_RAX] = x;
        return;
    }
    if (n >> 24 != 2) NO("this number belongs to nobody: %#lx", n);
    switch (n & 0xFFFFFF) {
    case 1: _exit(a & 255);
    case 3: x = read(a, (void *)b, c); break;
    case 4: x = write(a, (void *)b, c); break;
    case 5: { int fl = b & 3; if (b & ~0x1000603ul) NO("open with %#lx", b); if (b & 0x200) fl |= O_CREAT; if (b & 0x400) fl |= O_TRUNC; x = open((char *)a, fl, c); break; }
    case 6: x = close(a); break;
    case 73: x = munmap((void *)a, b); break;
    case 116: { struct timeval t; gettimeofday(&t, 0); ((int64_t *)a)[0] = t.tv_sec; ((int32_t *)a)[2] = t.tv_usec; if (c) *(uint64_t *)c = now(); x = 0; break; }
    case 197: { if (d != 0x1042 || (int64_t)e != -1) NO("mmap"); void *p = mmap((void *)a, b, c, MAP_PRIVATE | MAP_ANONYMOUS | MAP_NORESERVE, -1, 0); x = p == MAP_FAILED ? -1 : (int64_t)p; break; }
    case 230: x = poll((void *)a, b, c); break;
    case 500: x = b > 256 ? (errno = EIO, -1) : getrandom((void *)a, b, 0) == (ssize_t)b ? 0 : -1; break;
    default: NO("nobody knows the call %lu", n & 0xFFFFFF);
    }
    if (x == -1 && errno) { r[REG_EFL] |= 1; r[REG_RAX] = errno == ENAMETOOLONG ? 63 : errno; }
    else { r[REG_EFL] &= ~1ll; r[REG_RAX] = x; r[REG_RDX] = 0; }
}

static void broken(int sig, siginfo_t *info, void *ctx) {
    greg_t *r = ((ucontext_t *)ctx)->uc_mcontext.gregs;
    NO("signal %d at %#llx, address %p, stack %#llx, rax %#llx", sig, r[REG_RIP], info->si_addr, r[REG_RSP], r[REG_RAX]);
}

int main(int argc, char **argv, char **envp) {
    if (argc < 2) return 2;
    int fd = open(argv[1], O_RDONLY); struct stat st;
    if (fd < 0 || fstat(fd, &st)) NO("there is no %s", argv[1]);
    uint8_t *file = mmap(0, st.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
    uint32_t *h = (uint32_t *)file;
    if (h[0] != 0xFEEDFACF || h[1] != 0x01000007 || h[2] != 3 || h[3] != 2) NO("no program for an Intel Mac");
    uint8_t *p = file + 32, *end = p + h[5]; uint64_t start = 0, last = 0; int zero = 0, text = 0;
    for (uint32_t k = 0; k < h[4]; k++) {
        uint32_t cmd = ((uint32_t *)p)[0], size = ((uint32_t *)p)[1];
        if (size < 8 || size % 8 || p + size > end) NO("command %u has a wrong size", k);
        if (cmd == 0x19) {
            uint64_t *q = (uint64_t *)(p + 24); uint64_t at = q[0], len = q[1], off = q[2], have = q[3];
            uint32_t *m = (uint32_t *)(p + 56), max = m[0], prot = m[1], parts = m[2];
            if (size != 72 + 80 * parts) NO("sections of %.16s", p + 8);
            if (at % 4096 || len % 4096 || off % 4096) NO("%.16s does not start on a page", p + 8);
            if (have > len || off + have > (uint64_t)st.st_size) NO("%.16s reaches past the end of the file", p + 8);
            if (at < last) NO("%.16s lies on top of something", p + 8);
            if (prot & ~max || (prot & 6) == 6) NO("%.16s may be changed and run", p + 8);
            last = at + len;
            if (prot == 0) { if (at == 0 && len >= 4096) zero = 1; }
            else {
                if (off == 0 && have >= (uint64_t)(end - file)) text = prot == 5;
                void *want = (void *)at;
                if (mmap(want, len, 3, MAP_PRIVATE | MAP_ANONYMOUS | MAP_FIXED_NOREPLACE | MAP_NORESERVE, -1, 0) != want) NO("no room at %#lx", at);
                memcpy(want, file + off, have);
                mprotect(want, len, (prot & 1 ? PROT_READ : 0) | (prot & 2 ? PROT_WRITE : 0) | (prot & 4 ? PROT_EXEC : 0));
            }
        } else if (cmd == 5) {
            uint32_t *w = (uint32_t *)(p + 8);
            if (size != 184 || w[0] != 4 || w[1] != 42) NO("the registers");
            start = ((uint64_t *)(w + 2))[16];
            if (((uint64_t *)(w + 2))[7]) NO("a stack of its own needs a segment for it");
        } else NO("command %#x", cmd);
        p += size;
    }
    if (p != end) NO("the commands are longer than they say");
    if (!zero || !text || !start) NO("something is missing: empty page %d, code %d, start %#lx", zero, text, start);
    /* The stack of a program without dyld: how many arguments, them, 0, the environment, 0, and Apple's own words, 0 */
    uint64_t *stack = mmap(0, 8 << 20, 3, MAP_PRIVATE | MAP_ANONYMOUS, -1, 0); stack += (8 << 20) / 8 - 4096; uint64_t *s = stack;
    *s++ = argc - 1; for (int k = 1; k < argc; k++) *s++ = (uint64_t)argv[k];
    *s++ = 0; for (int k = 0; envp[k] && k < 1000; k++) *s++ = (uint64_t)envp[k];
    *s++ = 0; *s++ = (uint64_t)"executable_path="; *s++ = 0;
    static char other[65536]; stack_t alt = {.ss_sp = other, .ss_size = sizeof other}; sigaltstack(&alt, 0);
    struct sigaction sa = {.sa_sigaction = asked, .sa_flags = SA_SIGINFO | SA_ONSTACK | SA_NODEFER}; sigaction(SIGSYS, &sa, 0);
    sa.sa_sigaction = broken; sigaction(SIGSEGV, &sa, 0); sigaction(SIGBUS, &sa, 0); sigaction(SIGILL, &sa, 0);
    struct sock_filter rule[] = {
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, 0), BPF_JUMP(BPF_JMP | BPF_JGE | BPF_K, 0x1000000, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_TRAP),
        /* What comes from low addresses is the program itself, and it must not speak Linux */
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, 12), BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, 0, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_KILL_PROCESS), BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW)};
    struct sock_fprog prog = {sizeof rule / sizeof *rule, rule};
    if (prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0) || prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &prog)) NO("seccomp");
    __asm__ volatile("mov %0, %%rsp; xor %%eax,%%eax; xor %%ebx,%%ebx; xor %%edx,%%edx; xor %%ebp,%%ebp; jmp *%1" : : "S"(stack), "D"(start) : "memory");
    return 0;
}
