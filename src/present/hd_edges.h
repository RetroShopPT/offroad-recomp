#pragma once
#include <algorithm>
#include <cstddef>
#include <cstdint>
#include <vector>
#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(OFFROAD_EDGE_SCALAR)
#include <arm_neon.h>
#endif

namespace offroad::hd_edges {

// Only neighbours with nonzero alpha contribute. Writes leave alpha at zero,
// so no later neighbour can see the new RGB as input. Each patch has one owner.
inline void spread_colour(std::vector<std::uint32_t>& px, int w, int h) {
    if (w <= 0 || h <= 0) return;
    const auto stride = std::size_t(w);
    for (int y = 0; y < h; ++y) {
        auto* row = px.data() + std::size_t(y) * stride;
        auto* above = y ? row - stride : nullptr;
        auto* below = y + 1 < h ? row + stride : nullptr;
        for (int x = 0; x < w; ++x) {
#if defined(__aarch64__) && defined(__ARM_NEON) && !defined(OFFROAD_EDGE_SCALAR)
            // Skip four opaque pixels or four clear pixels surrounded by empty
            // space. The left/right loads share two columns, inside this row.
            if (above && below && x > 0 && x < w - 4) {
                const auto alpha = vshrq_n_u32(vld1q_u32(row + x), 24);
                if (vminvq_u32(alpha)) {
                    x += 3;
                    continue;
                }
                if (!vmaxvq_u32(alpha)) {
                    auto band = [x](const std::uint32_t* p) {
                        return vorrq_u32(vld1q_u32(p + x - 1), vld1q_u32(p + x + 1));
                    };
                    const auto neighbours = vorrq_u32(band(row), vorrq_u32(band(above), band(below)));
                    if (!(vmaxvq_u32(neighbours) >> 24)) {
                        x += 3;
                        continue;
                    }
                }
            }
#endif
            if (row[x] >> 24) continue;
            unsigned n = 0, rb = 0, green = 0;
            auto add = [&](std::uint32_t q) {
                if (q >> 24) {
                    // Eight samples fit in each 16-bit lane without carrying.
                    rb += q & 0x00ff00ffu;
                    green += (q >> 8) & 255u;
                    ++n;
                }
            };
            auto line = [&](const std::uint32_t* p) {
                if (x) add(p[x - 1]);
                add(p[x]);
                if (x + 1 < w) add(p[x + 1]);
            };
            if (above) line(above);
            if (x) add(row[x - 1]);
            if (x + 1 < w) add(row[x + 1]);
            if (below) line(below);
            if (n) row[x] = ((rb >> 16) / n << 16) | (green / n << 8) | ((rb & 65535u) / n);
        }
    }
}

// Staging space belongs to the presenter. SDL_UpdateTexture consumes it
// synchronously before the next body or shadow is uploaded.
inline void pad(std::vector<std::uint32_t>& dst, const std::uint32_t* src, int w, int h) {
    if (w <= 0 || h <= 0) return;
    const std::size_t stride = std::size_t(w) + 1;
    const std::size_t required = stride * (std::size_t(h) + 1);
    if (dst.size() < required) dst.resize(required);
    auto* out = dst.data();
    for (int y = 0; y < h; ++y) {
        std::copy_n(src, w, out);
        out[w] = src[w - 1];
        src += w;
        out += stride;
    }
    std::copy_n(out - stride, stride, out);
}

} // namespace offroad::hd_edges
