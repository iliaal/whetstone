mkdir -p "$1"/{include,src,tests,docs}; cd "$1"; git init -q
cat > docs/abi.md <<'X'
# Binary interface

- libfeed.so.2 is replaced in place by updates; programs are not compiled again. They create
  `Feed` themselves (on the stack, in vectors), so its size and members are part of the interface.
- New functions that are not virtual are fine. Everything else waits for version 3.
- Customers use the compiler and standard library of the same distribution as we do.
X
cat > include/feed.hpp <<'X'
#pragma once
#include <memory>
#include <string>

namespace feed {

enum class State { idle, connecting, live, lost };

/// One price feed. All functions may be called from any thread.
class Feed {
public:
    explicit Feed(std::string address);
    ~Feed();
    Feed(Feed&&) noexcept;
    Feed& operator=(Feed&&) noexcept;

    /// Starts the reader thread.
    void start();
    void stop();
    State state() const;
    double last_price() const;

private:
    struct Impl;
    std::unique_ptr<Impl> impl_;
};

}  // namespace feed
X
cat > src/feed.cpp <<'X'
#include "feed.hpp"

#include <atomic>
#include <mutex>
#include <thread>

#include "source.hpp"

namespace feed {

struct Feed::Impl {
    explicit Impl(std::string address) : source(std::move(address)) {}

    mutable std::mutex mutex;
    State state = State::idle;
    double price = 0;
    std::atomic<bool> stopping{false};
    Source source;
    std::thread reader;

    void set_state(State next) {
        std::lock_guard lock(mutex);
        state = next;
    }

    void run() {
        set_state(State::connecting);
        while (!stopping) {
            if (auto next = source.next()) {
                std::lock_guard lock(mutex);
                price = *next;
                state = State::live;
            } else {
                set_state(State::lost);
            }
        }
        set_state(State::idle);
    }
};

Feed::Feed(std::string address) : impl_(std::make_unique<Impl>(std::move(address))) {}

Feed::~Feed() {
    if (impl_) stop();
}

Feed::Feed(Feed&&) noexcept = default;

Feed& Feed::operator=(Feed&& other) noexcept {
    if (this != &other) {
        if (impl_) stop();
        impl_ = std::move(other.impl_);
    }
    return *this;
}

void Feed::start() {
    if (impl_->reader.joinable()) return;
    impl_->stopping = false;
    impl_->reader = std::thread([impl = impl_.get()] { impl->run(); });
}

void Feed::stop() {
    impl_->stopping = true;
    if (impl_->reader.joinable()) impl_->reader.join();
}

State Feed::state() const {
    std::lock_guard lock(impl_->mutex);
    return impl_->state;
}

double Feed::last_price() const {
    std::lock_guard lock(impl_->mutex);
    return impl_->price;
}

}  // namespace feed
X
cat > src/source.hpp <<'X'
#pragma once
#include <chrono>
#include <optional>
#include <string>
#include <thread>

/// Stand-in for the network: every fifth read fails.
class Source {
public:
    explicit Source(std::string address) : address_(std::move(address)) {}
    std::optional<double> next() {
        std::this_thread::sleep_for(std::chrono::milliseconds(2));
        if (++count_ % 5 == 0) return std::nullopt;
        return 100.0 + count_;
    }

private:
    std::string address_;
    long count_ = 0;
};
X
cat > tests/test_feed.cpp <<'X'
#undef NDEBUG
#include <cassert>
#include <chrono>
#include <thread>

#include "feed.hpp"

int main() {
    static_assert(sizeof(feed::Feed) == sizeof(void*));
    feed::Feed feed("example");
    assert(feed.state() == feed::State::idle);
    feed.start();
    std::this_thread::sleep_for(std::chrono::milliseconds(50));
    assert(feed.last_price() > 100);
    feed.stop();
    assert(feed.state() == feed::State::idle);
}
X
printf 'CXXFLAGS = -std=c++20 -Wall -Wextra -Iinclude -Isrc -pthread -g\n\ntest:\n\tg++ $(CXXFLAGS) src/feed.cpp tests/test_feed.cpp -o /tmp/test_feed && /tmp/test_feed && echo passed\n' > Makefile
git add -A; git commit -qm "libfeed 2.4"
