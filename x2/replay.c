#include <stdio.h>
#include <string.h>
#include "x2fixture.h"
#ifdef SIM
int x2_hvx(const unsigned char *,int,int *,int);
#else
#include "remote.h"
#include "pulidsp.h"
#endif
int main(void){
    puts("Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 replay");
    int rc=0,errors=0;
    int out[17*24];
#ifdef SIM
    if(!x2_hvx(records,325,out,17) || !x2_hvx(records,326,out,16) ||
       !x2_hvx(NULL,326,out,17) || !x2_hvx(records,326,NULL,17)) return 2;
#else
    remote_handle64 h;
    struct remote_rpc_control_unsigned_module u={.domain=CDSP_DOMAIN_ID,.enable=1};
    rc=remote_session_control(DSPRPC_CONTROL_UNSIGNED_MODULE,&u,sizeof(u));
    if(!rc) rc=pulidsp_open(pulidsp_URI "&_dom=cdsp",&h);
    if(rc){ fprintf(stderr,"open failed %x\n",rc); return 1; }
#endif
    int n=sizeof scores/sizeof *scores;
    for(int i=0;i<n;i+=24){
        int batch=n-i<24?n-i:24;
#ifdef SIM
        rc=x2_hvx(records+326*i,326*batch,out,17*batch);
#else
        rc=pulidsp_replay(h,records+326*i,326*batch,out,17*batch);
#endif
        if(rc){fprintf(stderr,"replay failed %x\n",rc);break;}
        for(int b=0;b<batch;b++){
            for(int j=0;j<16;j++) errors+=out[17*b+j]!=expected[(i+b)*16+j];
            errors+=memcmp(out+17*b+16,scores+i+b,4)!=0;
        }
    }
#ifndef SIM
    pulidsp_close(h);
#endif
    printf("%d sums + %d scaled blocks, %d differences\n",n*16,n,errors);
    return rc||errors;
}
