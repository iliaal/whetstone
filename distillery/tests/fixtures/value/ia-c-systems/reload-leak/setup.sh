mkdir -p "$1"; cd "$1"; git init -q; cat > AGENTS.md <<'X'
House rules: tabs, `goto out` for cleanup, errors are negative errno values, no new helper functions for a bug fix. Run `make test`.
X
cat > store.h <<'X'
#ifndef STORE_H
#define STORE_H
#include <stddef.h>
struct store { char *path; char *data; size_t len; char **index; size_t nindex; };
/* Loads path. On failure returns a negative errno value and leaves *st as it was. */
int store_load(struct store *st, const char *path);
void store_close(struct store *st);
#endif
X
cat > store.c <<'X'
#include "store.h"

#include <errno.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int read_all(FILE *f, char **out, size_t *len)
{
	char *buf = NULL, *tmp;
	size_t used = 0, cap = 0, n;

	do {
		if (used + 1 >= cap) {
			cap = cap ? cap * 2 : 64;
			tmp = realloc(buf, cap);
			if (!tmp)
				return -ENOMEM;
			buf = tmp;
		}
		n = fread(buf + used, 1, cap - used - 1, f);
		used += n;
	} while (n > 0);
	buf[used] = '\0';
	*out = buf;
	*len = used;
	return 0;
}

int store_load(struct store *st, const char *path)
{
	char *data = NULL, *p, *nl;
	char **index = NULL, **tmp;
	size_t len = 0, nindex = 0;
	FILE *f;
	int ret;

	f = fopen(path, "rb");
	if (!f)
		return -errno;

	ret = read_all(f, &data, &len);
	if (ret)
		goto out;

	for (p = data; *p; p = nl + 1) {
		nl = strchr(p, '\n');
		if (!nl) {
			ret = -EINVAL;
			goto out;
		}
		*nl = '\0';
		tmp = realloc(index, (nindex + 1) * sizeof(*index));
		if (!tmp) {
			ret = -ENOMEM;
			goto out;
		}
		index = tmp;
		index[nindex++] = p;
	}

	free(st->data);
	free(st->index);
	st->path = strdup(path);
	if (!st->path) {
		ret = -ENOMEM;
		goto out;
	}
	st->data = data;
	st->len = len;
	st->index = index;
	st->nindex = nindex;
	return 0;

out:
	free(data);
	fclose(f);
	return ret;
}

void store_close(struct store *st)
{
	free(st->path);
	free(st->data);
	free(st->index);
	memset(st, 0, sizeof(*st));
}
X
cat > test_store.c <<'X'
#include "store.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>

int main(void)
{
	struct store st = {0};
	FILE *f = fopen("t.txt", "w");

	fputs("a\nb\n", f);
	fclose(f);
	assert(store_load(&st, "t.txt") == 0);
	assert(st.nindex == 2 && !strcmp(st.index[1], "b"));
	store_close(&st);
	remove("t.txt");
	puts("ok");
	return 0;
}
X
printf 'CFLAGS=-std=c11 -D_POSIX_C_SOURCE=200809L -Wall -Wextra -g\ntest: test_store\n\t./test_store\ntest_store: test_store.c store.c store.h\n\t$(CC) $(CFLAGS) -o $@ test_store.c store.c\n.PHONY: test\n' > Makefile
printf 'test_store\n*.o\n' > .gitignore
git add -A; git commit -qm "store"
