/* Read an already checked ASCII LRAT and extract its final clause's
 * antecedents. This scanner is for analysis, not proof checking.
 * Output I <initial clause id> and G <id> <gate literals>.
 */
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <sys/mman.h>
#include <sys/stat.h>
#include <unistd.h>

static int number(const char **point) {
    while (**point == ' ' || **point == '\t') ++*point;
    int sign = 1, value = 0;
    if (**point == '-') {
        sign = -1;
        ++*point;
    }
    while (**point >= '0' && **point <= '9') {
        value = 10 * value + (**point - '0');
        ++*point;
    }
    return sign * value;
}

int main(int argc, char **argv) {
    if (argc != 4) {
        fprintf(stderr, "usage: diamond_lrat_extract PROOF.lrat INITIAL_CLAUSES MAX_GATE_VARIABLE\n");
        return 2;
    }
    int original = atoi(argv[2]), gate_max = atoi(argv[3]);
    int fd = open(argv[1], O_RDONLY);
    struct stat status;
    if (fd < 0 || fstat(fd, &status) || status.st_size < 2) return 2;
    const char *base = mmap(NULL, (size_t)status.st_size, PROT_READ, MAP_PRIVATE, fd, 0);
    close(fd);
    if (base == MAP_FAILED) return 2;
    const char *end = base + status.st_size;
    if (end[-1] != '\n') return 2;
    const char *tail = end - 2;
    while (tail > base && tail[-1] != '\n') --tail;
    int final = number(&tail);
    if (final <= original || number(&tail) != 0) {
        fprintf(stderr, "expected a final empty-clause addition\n");
        return 2;
    }

    const char **lines = calloc((size_t)final + 1, sizeof(*lines));
    uint8_t *used = calloc((size_t)final + 1, sizeof(*used));
    if (!used || !lines) return 2;
    for (const char *line = base; line < end;) {
        const char *p = line;
        int id = number(&p);
        while (*p == ' ') ++p;
        if (*p != 'd' && id > original && id <= final) lines[id] = p;
        while (line < end && *line != '\n') ++line;
        if (line < end) ++line;
    }

    used[final] = 1;
    for (int id = final; id > original; id--) {
        if (!used[id]) continue;
        if (!lines[id]) return 2;
        const char *p = lines[id];
        int literals[4], count = 0, x, gates = 1;
        while ((x = number(&p))) {
            if (count < 4) literals[count] = x;
            count++;
            if (abs(x) > gate_max) gates = 0;
        }
        if (gates && count <= 4) {
            printf("G %d", id);
            for (int j = 0; j < count; j++) printf(" %d", literals[j]);
            puts("");
        }
        while ((x = number(&p))) {
            int ancestor = abs(x);
            if (ancestor >= id) {
                fprintf(stderr, "forward antecedent %d in clause %d\n", ancestor, id);
                return 2;
            }
            used[ancestor] = 1;
        }
    }
    for (int i = 1; i <= original; i++) if (used[i]) printf("I %d\n", i);
    free(used);
    free(lines);
    munmap((void *)base, (size_t)status.st_size);
    return 0;
}
