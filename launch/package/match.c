/* Finds every piece of our files that also lies in the original game.

match <originals.txt> <targets.txt> <out.ops> [threads]     each list: one file a line

Every aligned block of BLOCK bytes of a target is looked up at every byte position of every original. What is found is stretched in
both directions as far as the bytes agree. The result is a list of copies for each target; what no copy covers is our own data.
So no piece of 2*BLOCK-1 bytes or more that stands in an original is left over, except plain repetitions: blocks that repeat
themselves every 1 to 12 bytes, such as zeros or a row of equal numbers.

out.ops, little endian: for each target u32 number of copies, then for each copy u64 place in the target, u32 original, u64 place in it,
u64 length. Copies are in order and do not overlap.

Build: gcc -O3 -march=native -o match.exe match.c
*/
#define WIN32_LEAN_AND_MEAN
#include <windows.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

enum { BLOCK = 32, NAMES = 8192 };
#define MUL 0x9E3779B97F4A7C15ull
#define NONE UINT64_MAX

typedef struct { char *name; const uint8_t *data; uint64_t size; } File;
typedef struct { uint64_t hash, source; } Slot;

static File old[NAMES], mine[NAMES];
static int olds, mines;
static Slot *table;
static uint64_t mask, *seen, seen_mask, high;
static volatile LONG next_old;
static volatile LONG64 done;

static void stop(const char *what, const char *name) { fprintf(stderr, "%s: %s\n", what, name); exit(1); }

static int read_list(const char *path, File *files) {
    FILE *f = fopen(path, "rb");
    char line[4096];
    int n = 0;
    if (!f) stop("cannot read", path);
    while (fgets(line, sizeof line, f)) {
        line[strcspn(line, "\r\n")] = 0;
        if (!*line) continue;
        if (n == NAMES) stop("too many files", path);
        wchar_t wide[4096];
        MultiByteToWideChar(CP_UTF8, 0, line, -1, wide, 4096);
        HANDLE h = CreateFileW(wide, GENERIC_READ, FILE_SHARE_READ, NULL, OPEN_EXISTING, 0, NULL);
        LARGE_INTEGER size;
        if (h == INVALID_HANDLE_VALUE || !GetFileSizeEx(h, &size)) stop("cannot open", line);
        files[n].name = _strdup(line);
        files[n].size = (uint64_t)size.QuadPart;
        if (size.QuadPart) {
            HANDLE m = CreateFileMappingW(h, NULL, PAGE_READONLY, 0, 0, NULL);
            files[n].data = m ? MapViewOfFile(m, FILE_MAP_READ, 0, 0, 0) : NULL;
            if (!files[n].data) stop("cannot map", line);
            CloseHandle(m);
        }
        CloseHandle(h);
        n++;
    }
    fclose(f);
    return n;
}

static int plain(const uint8_t *p) {
    for (int period = 1; period <= 12; period++)
        if (!memcmp(p, p+period, BLOCK-period)) return 1;
    return 0;
}

static uint64_t hash_of(const uint8_t *p) {
    uint64_t h = 0;
    for (int i = 0; i < BLOCK; i++) h = h*MUL+p[i]+1;
    return h;
}

static uint64_t mix(uint64_t h) { h ^= h >> 32; h *= 0xD6E8FEB86659FD93ull; return h ^ h >> 32; }

static Slot *find(uint64_t h) {
    for (uint64_t i = mix(h) & mask;; i = (i+1) & mask)
        if (!table[i].hash || table[i].hash == h) return table+i;
}

static DWORD WINAPI search(void *unused) {
    (void)unused;
    for (LONG n; (n = InterlockedIncrement(&next_old)-1) < olds;) {
        const uint8_t *p = old[n].data;
        uint64_t size = old[n].size;
        if (size < BLOCK) continue;
        uint64_t h = hash_of(p);
        for (uint64_t i = 0;; i++) {
            uint64_t m = mix(h) & seen_mask;
            if (seen[m >> 6] >> (m & 63) & 1) {
                Slot *s = find(h);
                if (s->hash) {
                    uint64_t here = (uint64_t)n << 40 | i, was = s->source;
                    while (here < was) {  /* the lowest place wins, so the result is the same each time */
                        uint64_t now = (uint64_t)InterlockedCompareExchange64((volatile LONG64 *)&s->source, (LONG64)here, (LONG64)was);
                        if (now == was) break;
                        was = now;
                    }
                }
            }
            if (i+BLOCK >= size) break;
            h = (h-(p[i]+1)*high)*MUL+p[i+BLOCK]+1;
        }
        InterlockedAdd64(&done, (LONG64)size);
    }
    return 0;
}

static void put(FILE *f, uint64_t v, int bytes) { fwrite(&v, 1, bytes, f); }

int main(int argc, char **argv) {
    if (argc < 4) { fprintf(stderr, "match <originals.txt> <targets.txt> <out.ops> [threads]\n"); return 2; }
    int threads = argc > 4 ? atoi(argv[4]) : 8;
    olds = read_list(argv[1], old);
    mines = read_list(argv[2], mine);
    uint64_t blocks = 0, room = 1 << 16;
    for (int n = 0; n < mines; n++) blocks += mine[n].size/BLOCK;
    while (room < blocks*2) room *= 2;
    table = calloc(room, sizeof *table);
    mask = room-1;
    seen_mask = room*8-1;
    seen = calloc(room/8, 8);
    if (!table || !seen) stop("no memory", "table");
    high = 1;
    for (int i = 1; i < BLOCK; i++) high *= MUL;
    for (int n = 0; n < mines; n++)
        for (uint64_t i = 0; i+BLOCK <= mine[n].size; i += BLOCK) {
            const uint8_t *p = mine[n].data+i;
            if (plain(p)) continue;
            uint64_t h = hash_of(p), m = mix(h) & seen_mask;
            if (!h) continue;
            Slot *s = find(h);
            s->hash = h;
            s->source = NONE;
            seen[m >> 6] |= 1ull << (m & 63);
        }
    HANDLE pool[64];
    if (threads < 1 || threads > 64) threads = 8;
    for (int i = 0; i < threads; i++) pool[i] = CreateThread(NULL, 0, search, NULL, 0, NULL);
    WaitForMultipleObjects(threads, pool, TRUE, INFINITE);

    FILE *out = fopen(argv[3], "wb");
    if (!out) stop("cannot write", argv[3]);
    uint64_t total = 0, copied = 0, copies = 0;
    for (int n = 0; n < mines; n++) {
        const uint8_t *t = mine[n].data;
        uint64_t size = mine[n].size, end = 0, at = 0;
        uint32_t count = 0;
        long long where = _ftelli64(out);
        put(out, 0, 4);
        while (at+BLOCK <= size) {
            Slot *s = plain(t+at) ? NULL : find(hash_of(t+at));
            if (!s || !s->hash || s->source == NONE) { at += BLOCK; continue; }
            int o = (int)(s->source >> 40);
            uint64_t from = s->source & 0xFFFFFFFFFFull, a = at, b = from, length = BLOCK;
            if (memcmp(t+at, old[o].data+from, BLOCK)) { at += BLOCK; continue; }  /* same hash, other bytes */
            while (a > end && b > 0 && t[a-1] == old[o].data[b-1]) { a--; b--; length++; }
            while (a+length < size && b+length < old[o].size && t[a+length] == old[o].data[b+length]) length++;
            put(out, a, 8); put(out, (uint64_t)o, 4); put(out, b, 8); put(out, length, 8);
            count++;
            copied += length;
            end = a+length;
            at = (end+BLOCK-1)/BLOCK*BLOCK;
            /* a block that the copy covers only in part is looked up too: step back to it, and begin where the copy ended */
            if (at > end && at >= BLOCK && at-BLOCK >= a) {
                uint64_t back = at-BLOCK;
                Slot *r = plain(t+back) ? NULL : find(hash_of(t+back));
                if (r && r->hash && r->source != NONE) {
                    int q = (int)(r->source >> 40);
                    uint64_t f2 = (r->source & 0xFFFFFFFFFFull)+(end-back), l2 = 0;
                    while (end+l2 < size && f2+l2 < old[q].size && t[end+l2] == old[q].data[f2+l2]) l2++;
                    if (l2 >= 16) {
                        put(out, end, 8); put(out, (uint64_t)q, 4); put(out, f2, 8); put(out, l2, 8);
                        count++;
                        copied += l2;
                        end += l2;
                        at = (end+BLOCK-1)/BLOCK*BLOCK;
                    }
                }
            }
        }
        _fseeki64(out, where, SEEK_SET);
        put(out, count, 4);
        _fseeki64(out, 0, SEEK_END);
        total += size;
        copies += count;
    }
    fclose(out);
    printf("%d originals (%.1f GB) against %d files: %.1f MB, of these %.1f MB found in the originals in %llu copies\n", olds, done/1e9, mines, total/1e6, copied/1e6, (unsigned long long)copies);
    return 0;
}
