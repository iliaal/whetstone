mkdir -p "$1"; cd "$1"; cat > tlv.h <<'X'
#ifndef TLV_H
#define TLV_H
#include <stddef.h>
#include <stdint.h>

enum tlv_status { TLV_OK = 0, TLV_ETRUNC, TLV_EFORMAT, TLV_ENOMEM, TLV_ELIMIT };

struct tlv_rec { uint16_t type; uint32_t len; unsigned char *val; };
struct tlv_list { struct tlv_rec *recs; size_t count; };

/*
 * Message layout, all integers big endian:
 *   magic  "TL"            2 bytes
 *   count                  u32, number of records
 *   count times:
 *     type                 u16
 *     len                  u32
 *     val                  len bytes
 *
 * Messages arrive from the network. tlv_parse copies the values, so the caller
 * may free buf afterwards. On any error *out is empty ({NULL, 0}) and nothing
 * is leaked. Bytes after the last record are TLV_EFORMAT. A record of type
 * TLV_NEST holds a complete message of its own; it is checked, too, but its
 * value is stored as plain bytes.
 */
#define TLV_NEST 0xffffu
enum tlv_status tlv_parse(const unsigned char *buf, size_t len, struct tlv_list *out);
void tlv_free(struct tlv_list *l);
#endif
X
printf 'CC=gcc\nCFLAGS=-std=c11 -Wall -Wextra -O2\ntlv.o: tlv.c tlv.h\n' > Makefile
