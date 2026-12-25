mkdir -p "$1"; cd "$1"; cat > session.c <<'X'
#include "session.h"

#include <ctype.h>
#include <errno.h>
#include <signal.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <unistd.h>

static struct session *table[SESSION_MAX];
static int stop;

static void on_term(int sig)
{
	(void)sig;
	stop = 1;
}

int session_install_handler(void)
{
	return signal(SIGTERM, on_term) == SIG_ERR ? -1 : 0;
}

/* Main loop of the accept thread. */
void session_wait(void)
{
	while (!stop)
		;
}

/* name comes from the client, at most SESSION_NAME_MAX characters. */
struct session *session_new(const char *name, size_t payload_len, const void *payload)
{
	struct session *s;
	size_t i, n = strlen(name);

	if (n > SESSION_NAME_MAX)
		return NULL;

	s = malloc(sizeof(*s) + payload_len);
	if (!s)
		return NULL;

	memcpy(s->name, name, n);
	s->name[n] = '\0';
	for (i = 0; i < n; i++)
		s->name[i] = tolower(s->name[i]);

	s->payload_len = payload_len;
	memcpy(s->payload, payload, payload_len);
	s->refs = 1;
	return s;
}

int session_register(struct session *s)
{
	int i;

	for (i = 0; i < SESSION_MAX; i++) {
		if (!table[i]) {
			table[i] = s;
			s->refs++;
			return i;
		}
	}
	return -ENOSPC;
}

struct session *session_get(int slot)
{
	if (slot > SESSION_MAX || slot < 0)
		return NULL;
	return table[slot];
}

void session_put(struct session *s)
{
	if (--s->refs == 0) {
		memset(s->secret, 0, sizeof(s->secret));
		free(s);
	}
}

/* Write everything or fail. */
int session_send(int fd, const struct session *s)
{
	size_t off = 0;

	while (off < s->payload_len) {
		ssize_t n = write(fd, s->payload + off, s->payload_len - off);

		if (n < 0)
			return -errno;
		off += n;
	}
	return 0;
}

/* Append payload to a log line buffer; returns bytes used. */
int session_describe(const struct session *s, char *buf, size_t size)
{
	int n = snprintf(buf, size, "%s:%zu ", s->name, s->payload_len);

	n += snprintf(buf + n, size - n, "refs=%d", s->refs);
	return n;
}
X
cat > session.h <<'X'
#ifndef SESSION_H
#define SESSION_H
#include <stddef.h>

#define SESSION_MAX 64
#define SESSION_NAME_MAX 32

struct session {
	char name[SESSION_NAME_MAX];
	unsigned char secret[32];
	int refs;
	size_t payload_len;
	unsigned char payload[];
};

int session_install_handler(void);
void session_wait(void);
/* payload_len is taken from the wire (64 bit). */
struct session *session_new(const char *name, size_t payload_len, const void *payload);
int session_register(struct session *s);
struct session *session_get(int slot);
void session_put(struct session *s);
int session_send(int fd, const struct session *s);
int session_describe(const struct session *s, char *buf, size_t size);
#endif
X
