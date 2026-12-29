#define CL_TARGET_OPENCL_VERSION 120
#include <CL/cl.h>
#include <stdio.h>
#include <math.h>
#include <string.h>
#include "x2fixture.h"
#define OK(e) do { int status=(e); if(status){fprintf(stderr,"%s: %d\n",#e,status);return 1;} } while(0)
#include "gpu_rows.h"
int main(int argc,char **argv){
    puts("Based on Loyal Puli 1.5 by Loyal (https://loyal.ai), Q2_X2 replay");
    cl_platform_id platform;
    cl_device_id gpu;
    OK(clGetPlatformIDs(1,&platform,NULL));
    OK(clGetDeviceIDs(platform,CL_DEVICE_TYPE_GPU,1,&gpu,NULL));
    char name[256],src[8192]={0};
    OK(clGetDeviceInfo(gpu,CL_DEVICE_NAME,sizeof name,name,NULL));
    puts(name);
    FILE *f=fopen("x2/adreno.cl","rb");
    if(!f || !fread(src,1,sizeof(src)-1,f) || !feof(f)) return 2;
    fclose(f);
    int err;
    cl_context ctx=clCreateContext(NULL,1,&gpu,NULL,NULL,&err); OK(err);
    cl_command_queue q=clCreateCommandQueue(ctx,gpu,0,&err); OK(err);
    const char *code=src;
    cl_program p=clCreateProgramWithSource(ctx,1,&code,NULL,&err); OK(err);
    if(clBuildProgram(p,1,&gpu,"-cl-std=CL1.2",NULL,NULL)){
        char log[8192]={0};
        clGetProgramBuildInfo(p,gpu,CL_PROGRAM_BUILD_LOG,sizeof log,log,NULL);
        fprintf(stderr,"%s\n",log);
        return 3;
    }
    cl_kernel k=clCreateKernel(p,"x2_dot",&err); OK(err);
    cl_mem buf[4];
    size_t sizes[]={sizeof records,sizeof scales,sizeof expected,sizeof scores};
    for(int i=0;i<4;i++){
        buf[i]=clCreateBuffer(ctx,i<2?CL_MEM_READ_ONLY:CL_MEM_WRITE_ONLY,sizes[i],NULL,&err);
        OK(err);
        OK(clSetKernelArg(k,i,sizeof buf[i],&buf[i]));
    }
    OK(clEnqueueWriteBuffer(q,buf[0],CL_TRUE,0,sizeof records,records,0,NULL,NULL));
    OK(clEnqueueWriteBuffer(q,buf[1],CL_TRUE,0,sizeof scales,scales,0,NULL,NULL));
    size_t n=sizeof scores/sizeof *scores;
    int sums[sizeof expected/sizeof *expected];
    float values[sizeof scores/sizeof *scores];
    OK(clEnqueueNDRangeKernel(q,k,1,NULL,&n,NULL,0,NULL,NULL));
    OK(clEnqueueReadBuffer(q,buf[2],CL_TRUE,0,sizeof sums,sums,0,NULL,NULL));
    OK(clEnqueueReadBuffer(q,buf[3],CL_TRUE,0,sizeof values,values,0,NULL,NULL));
    for(size_t i=0;i<n*16;i++) if(sums[i]!=expected[i]) {fprintf(stderr,"sum %zu\n",i);return 4;}
    for(size_t i=0;i<n;i++) if(!isfinite(values[i])||values[i]!=scores[i]){
        fprintf(stderr,"score %zu: %.9g vs %.9g\n",i,values[i],scores[i]);return 5;}
    printf("%zu exact sums, %zu exact scaled blocks\n",n*16,n);
    for(int i=0;i<4;i++) clReleaseMemObject(buf[i]);
    if(argc==2 && !strcmp(argv[1],"--rows")) OK(gpu_rows(ctx,q,p));
    if(argc==3 && !strcmp(argv[1],"--matrices")) OK(gpu_matrices(ctx,q,p,argv[2]));
    clReleaseKernel(k);clReleaseProgram(p);clReleaseCommandQueue(q);clReleaseContext(ctx);
}
