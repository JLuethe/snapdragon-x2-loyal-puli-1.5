#if defined(__aarch64__)
        if constexpr (std::is_same_v<src_t, float>) {
            if (n == 512) {
                // Fuse normalization and the first two butterfly stages on input.
                for (int j = 0; j < 512; j += 4) {
                    const volatile float a = src_row[j] * scale, b = src_row[j+1] * scale;
                    const volatile float c = src_row[j+2] * scale, d = src_row[j+3] * scale;
                    dst_row[j]   = (a+b) + (c+d);
                    dst_row[j+1] = (a-b) + (c-d);
                    dst_row[j+2] = (a+b) - (c+d);
                    dst_row[j+3] = (a-b) - (c-d);
                }
                for (int len = 4; len < 512; len *= 2) {
                    for (int i = 0; i < 512; i += 2*len) {
                        for (int j = i; j < i+len; j += 4) {
                            const auto a = vld1q_f32(dst_row+j);
                            const auto b = vld1q_f32(dst_row+j+len);
                            vst1q_f32(dst_row+j, vaddq_f32(a,b));
                            vst1q_f32(dst_row+j+len, vsubq_f32(a,b));
                        }
                    }
                }
                continue;
            }
        }
#endif
