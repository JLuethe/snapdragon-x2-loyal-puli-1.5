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
