mkdir -p "$1"/{include,src}; cd "$1"; git init -q
cat > include/pool.hpp <<'X'
#pragma once
#include <atomic>
#include <condition_variable>
#include <deque>
#include <functional>
#include <future>
#include <mutex>
#include <thread>
#include <vector>

/// A fixed number of threads that run tasks in the order of submission.
class Pool {
public:
    explicit Pool(unsigned threads) {
        for (unsigned i = 0; i < threads; ++i) threads_.emplace_back([this] { run(); });
    }

    ~Pool() {
        stop_ = true;
        wake_.notify_all();
        for (auto& thread : threads_) thread.join();
    }

    Pool(const Pool&) = delete;
    Pool& operator=(const Pool&) = delete;

    void post(std::function<void()> task) {
        {
            std::lock_guard lock(mutex_);
            tasks_.push_back(std::move(task));
        }
        wake_.notify_one();
    }

    template <class F>
    auto submit(F f) -> std::future<decltype(f())> {
        auto task = std::make_shared<std::packaged_task<decltype(f())()>>(std::move(f));
        auto result = task->get_future();
        post([task] { (*task)(); });
        return result;
    }

private:
    void run() {
        for (;;) {
            std::function<void()> task;
            {
                std::unique_lock lock(mutex_);
                wake_.wait(lock, [this] { return stop_ || !tasks_.empty(); });
                if (stop_) return;
                task = std::move(tasks_.front());
                tasks_.pop_front();
            }
            task();
        }
    }

    std::mutex mutex_;
    std::condition_variable wake_;
    std::deque<std::function<void()>> tasks_;
    std::atomic<bool> stop_{false};
    std::vector<std::thread> threads_;
};
X
cat > src/image.hpp <<'X'
#pragma once
#include <cstddef>
#include <cstdint>
#include <cstring>

/// Pixels, four bytes each.
class Image {
public:
    Image(int width, int height) : width_(width), height_(height), pixels_(new std::uint8_t[size()]) {}
    Image(const Image& other) : Image(other.width_, other.height_) { std::memcpy(pixels_, other.pixels_, size()); }
    Image& operator=(const Image& other) {
        delete[] pixels_;
        width_ = other.width_;
        height_ = other.height_;
        pixels_ = new std::uint8_t[size()];
        std::memcpy(pixels_, other.pixels_, size());
        return *this;
    }
    ~Image() { delete[] pixels_; }

    std::size_t size() const { return width_ * height_ * 4; }
    int width() const { return width_; }
    int height() const { return height_; }
    std::uint8_t* row(int y) { return pixels_ + static_cast<std::size_t>(y) * width_ * 4; }

private:
    int width_;
    int height_;
    std::uint8_t* pixels_;
};
X
cat > src/cache.hpp <<'X'
#pragma once
#include <functional>
#include <list>
#include <mutex>
#include <string>
#include <string_view>
#include <unordered_map>

/// Keeps the last `most` encoded images. All functions may be called from any thread.
class Cache {
public:
    using Evicted = std::function<void(const std::string& key)>;

    Cache(std::size_t most, Evicted on_evict) : most_(most), on_evict_(std::move(on_evict)) {}

    /// The bytes, or an empty view when the key is not there.
    std::string_view get(const std::string& key) {
        std::lock_guard lock(mutex_);
        auto it = entries_.find(key);
        if (it == entries_.end()) return {};
        order_.splice(order_.begin(), order_, it->second.place);
        return it->second.bytes;
    }

    void put(const std::string& key, std::string bytes) {
        std::lock_guard lock(mutex_);
        if (auto it = entries_.find(key); it != entries_.end()) {
            it->second.bytes = std::move(bytes);
            return;
        }
        order_.push_front(key);
        entries_[key] = {std::move(bytes), order_.begin()};
        if (entries_.size() > most_) {
            const std::string last = order_.back();
            order_.pop_back();
            entries_.erase(last);
            on_evict_(last);
        }
    }

private:
    struct Entry {
        std::string bytes;
        std::list<std::string>::iterator place;
    };
    std::size_t most_;
    Evicted on_evict_;
    std::mutex mutex_;
    std::list<std::string> order_;
    std::unordered_map<std::string, Entry> entries_;
};
X
cat > src/service.cpp <<'X'
#include <optional>
#include <string>
#include <vector>

#include "../include/pool.hpp"
#include "cache.hpp"
#include "image.hpp"

namespace {

std::string hex(std::string_view text) {
    static const auto table = [] {
        std::vector<std::string> all;
        for (int i = 0; i < 256; ++i) {
            const char* digits = "0123456789abcdef";
            all.push_back({digits[i / 16], digits[i % 16]});
        }
        return all;
    }();
    std::string out;
    for (char c : text) out += table[c];
    return out;
}

std::string_view thumbnail_key(const std::string& name, int size) {
    return hex(name) + "-" + std::to_string(size);
}

}  // namespace

/// Upload: "width height\n", then the pixels.
std::optional<Image> read_image(const std::string& body) {
    int width = 0, height = 0, used = 0;
    if (std::sscanf(body.c_str(), "%d %d\n%n", &width, &height, &used) != 2) return std::nullopt;
    if (width <= 0 || height <= 0) return std::nullopt;
    Image image(width, height);
    if (body.size() - used < image.size()) return std::nullopt;
    for (int y = 0; y < height; ++y)
        std::memcpy(image.row(y), body.data() + used + static_cast<std::size_t>(y) * width * 4, static_cast<std::size_t>(width) * 4);
    return image;
}

std::string encode(const Image& image, int size);

class Service {
public:
    explicit Service(Pool& pool) : pool_(pool), cache_(500, [this](const std::string&) { ++evicted_; }) {}

    /// Make the thumbnails of an album ready; returns at once.
    void warm(const std::vector<std::string>& names, const std::vector<Image>& images) {
        for (std::size_t i = 0; i < names.size(); ++i)
            pool_.post([&, i] { cache_.put(std::string(thumbnail_key(names[i], 200)), encode(images[i], 200)); });
    }

    std::string thumbnail(const std::string& name) { return std::string(cache_.get(std::string(thumbnail_key(name, 200)))); }

private:
    Pool& pool_;
    Cache cache_;
    long evicted_ = 0;
};
X
git add -A; git commit -qm "Image service"
