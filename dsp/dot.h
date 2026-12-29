// One packed TQ1_G block and 256 signed activation bytes per record.
// Emit the exact integer dot before applying each group's gain.
static int replay_blocks(const unsigned char *data, int bytes, int *sums, int count) {
    if (!data || !sums || bytes <= 0 || bytes%314 || count != (bytes/314)*16) return 1;
    static const unsigned powers[] = {1,3,9,27,81};
    for (; bytes; bytes-=314, data+=314) {
        const signed char *a = (const signed char *)(data+58);
        for (int j=0; j<256; j+=16) {
            int sum=0;
            for (int k=j; k<j+16; ++k) {
                int p = k<160 ? k/32 : k<240 ? (k-160)/16 : (k-240)/4;
                int index = k<160 ? k%32 : k<240 ? 32+k%16 : 48+k%4;
                unsigned q = (data[index]*powers[p]) & 255;
                sum += ((int)(q*3/256)-1)*a[k];
            }
            *sums++ = sum;
        }
    }
    return 0;
}
