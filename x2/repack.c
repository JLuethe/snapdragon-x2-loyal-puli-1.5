// Puli X2: four 64-value planes, then untouched gain and scale bytes.
#include <stdint.h>
#include <string.h>
#include <stddef.h>

int x2_repack(const uint8_t *src, uint8_t *dst, size_t blocks) {
    static const unsigned mul[5] = {1,3,9,27,81};
    if (!src || !dst) return -1;
    for (size_t i=0; i<blocks; ++i, src+=58, dst+=70) {
        uint8_t trits[256];
        for (int p=0;p<5;p++) {
            for (int j=0;j<32;j++) trits[32*p+j]=(uint8_t)(src[j]*mul[p])*3>>8;
            for (int j=0;j<16;j++) trits[160+16*p+j]=(uint8_t)(src[32+j]*mul[p])*3>>8;
        }
        for (int j=0;j<16;j++) trits[240+j]=(uint8_t)(src[48+j%4]*mul[j/4])*3>>8;
        for (int j=0;j<64;j++)
            dst[j]=trits[j]|(trits[64+j]<<2)|(trits[128+j]<<4)|(trits[192+j]<<6);
        memcpy(dst+64,src+52,6);
        // Reconstruct using logical indices rather than the packer's loop structure.
        for (int j=0;j<256;j++) {
            int index=j<160 ? j%32 : j<240 ? 32+j%16 : 48+j%4;
            int p=j<160 ? j/32 : j<240 ? (j-160)/16 : (j-240)/4;
            int q=(src[index]*mul[p])&255;
            if (((dst[j%64]>>(2*(j/64)))&3) != (q>=86)+(q>=171)) return 1;
        }
        if (memcmp(src+52,dst+64,6)) return 2;
    }
    return 0;
}
