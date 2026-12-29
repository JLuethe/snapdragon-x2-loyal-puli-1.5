#include "pulidsp.h"
#include "qurt.h"
int x2_hvx(const unsigned char *,int,int *,int);
int pulidsp_open(const char *uri, remote_handle64 *h){ (void)uri; *h=1; return 0; }
int pulidsp_close(remote_handle64 h){ (void)h; return 0; }
int pulidsp_replay(remote_handle64 h,const uint8 *data,int bytes,int32 *sums,int count){
    (void)h;
    if(bytes<=0 || bytes>326*32 || bytes%326 || count!=bytes/326*17) return 1;
    if(qurt_hvx_lock(QURT_HVX_MODE_128B)!=0) return 2;
    int rc=x2_hvx(data,bytes,(int *)sums,count);
    qurt_hvx_unlock();
    return rc;
}

#include "HAP_perf.h"
int pulidsp_timed(remote_handle64 h,const uint8 *data,int bytes,int32 *sums,int count,uint32 *elapsed_us){
    uint64 start=HAP_perf_get_time_us();
    int rc=pulidsp_replay(h,data,bytes,sums,count);
    *elapsed_us=(uint32)(HAP_perf_get_time_us()-start);
    return rc;
}

int x2_project(const uint8 *,const uint8 *,int,int32 *,int);
int pulidsp_project(remote_handle64 h,const uint8 *w,int bytes,const uint8 *a,int len,
                    int32 *out,int count,uint32 *elapsed_us){
    (void)h;
    *elapsed_us=0;
    if(count<=0 || count>128 || len<=0 || len%292 || len>78*292 ||
       bytes!=count*(len/292)*70 || bytes>128*1024) return 1;
    uint64 start=HAP_perf_get_time_us();
    if(qurt_hvx_lock(QURT_HVX_MODE_128B)!=0) return 2;
    int rc=x2_project(w,a,len/292,out,count);
    qurt_hvx_unlock();
    *elapsed_us=(uint32)(HAP_perf_get_time_us()-start);
    return rc;
}
