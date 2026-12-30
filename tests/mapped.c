// Confirm host DMA mappings and descriptors are released even on early return.
// No model is opened and no DSP session is required.
#include "rpcmem.h"
#include <errno.h>
#include <fcntl.h>
#include <stdint.h>
#include <stdio.h>
#include <sys/mman.h>
#include <unistd.h>

static int probe(int early) {
  size_t page = (size_t)sysconf(_SC_PAGESIZE);
  unsigned char status;
  unsigned char *buf = rpcmem_alloc_def(page);
  if (!buf)
    return 1;
  int fd = rpcmem_to_fd(buf), rc = 0;
  if (fd < 0 || fcntl(fd, F_GETFD) < 0 || mincore(buf, page, &status)) {
    rc = 2;
    goto cleanup;
  }
  if (early)
    goto cleanup;
  buf[0] = 0x42;
  buf[page - 1] = 0x31;
  if (rpcmem_to_fd(buf) != fd)
    rc = 3;
cleanup:
  rpcmem_free(buf);
  if (rc)
    return rc;
  if (fcntl(fd, F_GETFD) != -1 || errno != EBADF)
    return 4;
  if (mincore(buf, page, &status) != -1 || errno != ENOMEM)
    return 5;
  return 0;
}
int main(void) {
  rpcmem_init();
  int rc = 0;
  for (int i = 0; i < 8 && !rc; i++)
    rc = probe(i % 2);
  rpcmem_deinit();
  if (rc)
    fprintf(stderr, "DMA lifetime check failed at %d\n", rc);
  else
    puts("8 FastRPC buffers unmapped and descriptors closed, including four "
         "early exits");
  return rc;
}
