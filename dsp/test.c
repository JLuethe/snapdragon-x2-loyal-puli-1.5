#include <stdio.h>
#include "fixture.h"
#ifdef SIM
#include "dot.h"
#else
#include "remote.h"
#include "pulidsp.h"
#endif

int main(void) {
    printf("Powered by Loyal Puli 1.5 by Loyal (https://loyal.ai)\n");
    enum { count = sizeof(expected)/sizeof(int) };
#ifdef SIM
    int result[count];
    int rc = replay_blocks(data,sizeof(data),result,count);
#else
    int32 result[count];
    remote_handle64 h;
    struct remote_rpc_control_unsigned_module u = {.domain=CDSP_DOMAIN_ID, .enable=1};
    int rc = remote_session_control(DSPRPC_CONTROL_UNSIGNED_MODULE,&u,sizeof(u));
    if (!rc) rc = pulidsp_open(pulidsp_URI "&_dom=cdsp",&h);
    if (rc) { fprintf(stderr,"DSP open failed %x\n",rc); return 1; }
    rc = pulidsp_replay(h,data,sizeof(data),result,count);
    pulidsp_close(h);
#endif
    if (rc) { fprintf(stderr,"replay error %x\n",rc); return 1; }
    for (int i=0;i<count;i++) if (result[i]!=expected[i]) {
        fprintf(stderr,"mismatch at %d\n",i);
        return 1;
    }
    printf("%d group sums exact\n",count);
    return 0;
}
