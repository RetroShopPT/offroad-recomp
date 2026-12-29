// Standalone CPU comparison with the previous HD edge pass. No SDL or assets.
#include "hd_edges.h"
#include <chrono>
#include <cstdio>
#include <random>
#include <cstdlib>

namespace reference {
// Gives the clear pixels beside a picture its colour, clear as they stay: enlarged, its edge
// would be mixed with theirs, which is black.
void spread_colour(std::vector<std::uint32_t>& px, int w, int h) {
    const std::vector<std::uint32_t> from = px;
    auto solid = [&](int x, int y) {
        const std::uint32_t c = x < 0 || y < 0 || x >= w || y >= h ? 0 : from[std::size_t(y) * std::size_t(w) + std::size_t(x)];
        return c >> 24 ? c : 0;
    };
    for (int y = 0; y < h; ++y)
        for (int x = 0; x < w; ++x) {
            std::uint32_t& c = px[std::size_t(y) * std::size_t(w) + std::size_t(x)];
            if (c >> 24) continue;
            std::uint32_t n = 0, sum[3] = {};
            for (const std::uint32_t q : {solid(x - 1, y), solid(x + 1, y), solid(x, y - 1), solid(x, y + 1), solid(x - 1, y - 1),
                                          solid(x + 1, y - 1), solid(x - 1, y + 1), solid(x + 1, y + 1)}) {
                if (!q) continue;
                ++n;
                for (int i = 0; i < 3; ++i) sum[i] += q >> (i * 8) & 255;
            }
            if (n) c = (sum[2] / n) << 16 | (sum[1] / n) << 8 | sum[0] / n;
        }
}


}

using Pixels = std::vector<std::uint32_t>;

static Pixels make(int w, int h, int mode, std::mt19937& rng) {
    Pixels p(w*h);
    for (int y=0; y<h; ++y) for (int x=0; x<w; ++x) {
        const auto v = rng();
        const int dx = x - w/2, dy = y - h/2;
        const bool solid = mode == 0 ? false : mode == 1 ? true : mode == 2 ? (v & 4) != 0 :
            dx*dx + 2*dy*dy < (w*w+h*h)/10;
        p[y*w+x] = (v & 0x00ffffff) | (solid ? ((1u+v%255)<<24) : 0u);
    }
    return p;
}

int main(int argc, char**) {
    std::mt19937 rng(189);
    Pixels tmp;
    int total=0;
    for (int w: {1,2,3,4,5,6,7,8,9,15,16,17,29,53,64,100,217,320})
        for (int h: {1,2,3,5,8,15,19,32,89,150,240}) for (int mode=0;mode<4;++mode) {
            Pixels p=make(w,h,mode,rng), expected=p;
            reference::spread_colour(expected,w,h);
            offroad::hd_edges::spread_colour(p,w,h);
            if (p!=expected) return 1;
            offroad::hd_edges::pad(tmp,p.data(),w,h);
            for (int y=0;y<=h;++y) for (int x=0;x<=w;++x)
                if (tmp[y*(w+1)+x]!=expected[std::min(y,h-1)*w+std::min(x,w-1)]) return 2;
            ++total;
        }
    std::printf("PASS %d alpha, border and upload comparisons\n",total);
    if (argc==1) return 0;
    for (int mode: {3,2}) {
        const int w=156,h=112, iterations=120;
        const auto original=make(w,h,mode,rng);
        Pixels work;
        double times[2][9]{};
        unsigned checksum[2]{};
        for (int run=0;run<9;++run) for (int step=0;step<2;++step) {
            const int which=(step+run)%2;
            auto start=std::chrono::steady_clock::now();
            for(int i=0;i<iterations;++i) {
                work=original;
                if (which) offroad::hd_edges::spread_colour(work,w,h);
                else reference::spread_colour(work,w,h);
                checksum[which]+=work[(i*79)%work.size()];
            }
            times[which][run]=std::chrono::duration<double,std::micro>(std::chrono::steady_clock::now()-start).count()/iterations;
        }
        if(checksum[0]!=checksum[1]) return 3;
        for(auto& row: times) std::sort(row,row+9);
        std::printf("%s median us: old %.2f new %.2f speedup %.2fx\n",mode==3?"silhouette":"noise",times[0][4],times[1][4],times[0][4]/times[1][4]);
    }
}
