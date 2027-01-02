// Optimierte C++-Fassung: GMP-C-Schnittstelle ohne Zwischenobjekte, Rechenschritte
// wie in der optimierten Rust-Fassung (Verschieben statt Multiplizieren).
#include <cstdio>
#include <cstdlib>
#include <gmp.h>
#include <string>

namespace {

class Spigot {
public:
    Spigot() {
        mpz_init_set_ui(q_, 1);
        mpz_init(r_);
        mpz_init_set_ui(t_, 1);
        mpz_inits(a_, b_, nullptr);
    }
    ~Spigot() { mpz_clears(q_, r_, t_, a_, b_, nullptr); }
    Spigot(const Spigot &) = delete;
    Spigot &operator=(const Spigot &) = delete;

    unsigned next() {
        for (;;) {
            next_term();
            if (mpz_cmp(q_, r_) > 0)
                continue;
            const unsigned d = extract(3);
            if (d != extract(4))
                continue;
            produce(d);
            return d;
        }
    }

private:
    void next_term() {
        ++k_;
        const unsigned long k2 = 2 * k_ + 1;
        mpz_mul_2exp(a_, q_, 1);
        mpz_add(r_, r_, a_);
        mpz_mul_ui(r_, r_, k2);
        mpz_mul_ui(t_, t_, k2);
        mpz_mul_ui(q_, q_, k_);
    }

    unsigned extract(unsigned n) {
        if (n == 4)
            mpz_mul_2exp(a_, q_, 2);
        else
            mpz_mul_ui(a_, q_, n);
        mpz_add(b_, a_, r_);
        mpz_tdiv_q(a_, b_, t_);
        return mpz_get_ui(a_);
    }

    void produce(unsigned n) {
        mpz_mul_ui(q_, q_, 10);
        mpz_submul_ui(r_, t_, n);
        mpz_mul_ui(r_, r_, 10);
    }

    mpz_t q_, r_, t_, a_, b_;
    unsigned long k_ = 0;
};

} // namespace

int main(int argc, char **argv) {
    const int n = argc > 1 ? std::atoi(argv[1]) : 27;
    Spigot spigot;
    std::string out;
    for (int done = 0; done < n;) {
        const int count = n - done < 10 ? n - done : 10;
        for (int i = 0; i < count; i++)
            out += static_cast<char>('0' + spigot.next());
        out.append(10 - count, ' ');
        done += count;
        out += "\t:" + std::to_string(done) + '\n';
    }
    std::fwrite(out.data(), 1, out.size(), stdout);
}
