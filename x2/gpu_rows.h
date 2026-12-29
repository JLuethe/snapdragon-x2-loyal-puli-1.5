static int gpu_rows(cl_context ctx,cl_command_queue q,cl_program p){
    enum { N=12, B=26 };
    unsigned char acts[B*292], weights[N*B*70];
    float gain[N], ref[N], expected_out[N], result[N*2];
    FILE *f=fopen("build/x2hex/rows.bin","rb");
    if(!f)return 1;
    void *inputs[]={acts,weights,gain,ref,expected_out};
    size_t lengths[]={sizeof acts,sizeof weights,sizeof gain,sizeof ref,sizeof expected_out};
    for(int i=0;i<5;i++)if(fread(inputs[i],1,lengths[i],f)!=lengths[i]){fclose(f);return 2;}
    fclose(f);
    int err,blocks=B;
    cl_kernel k=clCreateKernel(p,"x2_rows",&err); OK(err);
    cl_mem buf[5];
    const void *data[]={weights,acts,scales,gain,NULL};
    size_t sizes[]={sizeof weights,sizeof acts,sizeof scales,sizeof gain,sizeof result};
    for(int i=0;i<5;i++){
        buf[i]=clCreateBuffer(ctx,i==4?CL_MEM_WRITE_ONLY:CL_MEM_READ_ONLY,sizes[i],NULL,&err);
        OK(err);
        OK(clSetKernelArg(k,i,sizeof buf[i],&buf[i]));
        if(data[i])OK(clEnqueueWriteBuffer(q,buf[i],CL_TRUE,0,sizes[i],data[i],0,NULL,NULL));
    }
    OK(clSetKernelArg(k,5,sizeof blocks,&blocks));
    size_t n=N;
    OK(clEnqueueNDRangeKernel(q,k,1,NULL,&n,NULL,0,NULL,NULL));
    OK(clEnqueueReadBuffer(q,buf[4],CL_TRUE,0,sizeof result,result,0,NULL,NULL));
    for(int i=0;i<5;i++)clReleaseMemObject(buf[i]);
    clReleaseKernel(k);
    for(int i=0;i<N;i++){
        if(!isfinite(result[2*i]) || result[2*i]!=ref[i] || result[2*i+1]!=expected_out[i]){
            fprintf(stderr,"GPU row %d got %.9g expected %.9g\n",i,result[2*i],ref[i]);
            return 3;
        }
    }
    puts("Adreno 12/12 complete rows exact before and after output scale");
    return 0;
}

// Queue bounded tiles. A blocking read completes each tile before buffer reuse.
static int gpu_matrices(cl_context ctx,cl_command_queue q,cl_program p,const char *path){
    enum { TILE=256, MAX_B=78, MAX_N=19968 };
    static unsigned char acts[MAX_B*292], weights[TILE*MAX_B*70];
    static float gain[MAX_N],ref[MAX_N],result[TILE*2];
    FILE *f=fopen(path,"rb");
    if(!f)return 1;
    int err;
    cl_kernel k=clCreateKernel(p,"x2_rows",&err); OK(err);
    cl_mem buf[5];
    size_t sizes[]={sizeof weights,sizeof acts,sizeof scales,TILE*4,sizeof result};
    for(int i=0;i<5;i++){
        buf[i]=clCreateBuffer(ctx,i==4?CL_MEM_WRITE_ONLY:CL_MEM_READ_ONLY,sizes[i],NULL,&err);
        OK(err);
        OK(clSetKernelArg(k,i,sizeof buf[i],&buf[i]));
    }
    OK(clEnqueueWriteBuffer(q,buf[2],CL_TRUE,0,sizeof scales,scales,0,NULL,NULL));
    int total=0;
    for(int m=0;m<6;m++){
        char name[48];
        int n,b;
        if(fread(name,1,48,f)!=48 || name[47] || fread(&n,4,1,f)!=1 || fread(&b,4,1,f)!=1 ||
           n<1 || n>MAX_N || b<1 || b>MAX_B)return 2;
        if(fread(acts,292,b,f)!=(size_t)b || fread(gain,4,n,f)!=(size_t)n ||
           fread(ref,4,n,f)!=(size_t)n)return 3;
        OK(clSetKernelArg(k,5,sizeof b,&b));
        OK(clEnqueueWriteBuffer(q,buf[1],CL_TRUE,0,b*292,acts,0,NULL,NULL));
        for(int r=0;r<n;r+=TILE){
            size_t len=n-r<TILE?n-r:TILE;
            size_t bytes=len*b*70;
            if(fread(weights,1,bytes,f)!=bytes)return 4;
            OK(clEnqueueWriteBuffer(q,buf[0],CL_TRUE,0,bytes,weights,0,NULL,NULL));
            OK(clEnqueueWriteBuffer(q,buf[3],CL_TRUE,0,len*4,gain+r,0,NULL,NULL));
            OK(clEnqueueNDRangeKernel(q,k,1,NULL,&len,NULL,0,NULL,NULL));
            OK(clEnqueueReadBuffer(q,buf[4],CL_TRUE,0,len*8,result,0,NULL,NULL));
            for(size_t j=0;j<len;j++){
                int i=r+j;
                if(!isfinite(result[2*j]) || result[2*j]!=ref[i] ||
                   result[2*j+1]!=ref[i]*gain[i]){
                    fprintf(stderr,"%s row %d got %.9g expected %.9g\n",name,i,result[2*j],ref[i]);
                    return 5;
                }
            }
        }
        total+=n;
        printf("%s %d x %d exact\n",name,n,b*256);
    }
    int complete=total==61440 && fgetc(f)==EOF && !ferror(f);
    fclose(f);
    for(int i=0;i<5;i++)clReleaseMemObject(buf[i]);
    clReleaseKernel(k);
    return !complete;
}
