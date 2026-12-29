#include "pulidsp.h"
#include "dot.h"
int pulidsp_open(const char *uri, remote_handle64 *h) { (void)uri; *h=1; return 0; }
int pulidsp_close(remote_handle64 h) { (void)h; return 0; }
int pulidsp_replay(remote_handle64 h, const uint8 *data, int bytes, int32 *sums, int count) {
    (void)h;
    return replay_blocks(data,bytes,(int *)sums,count);
}
