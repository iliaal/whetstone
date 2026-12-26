mkdir -p "$1/src"; cd "$1"; git init -q
cat > README.md <<'X'
# importer

Reads measurement records, sorts them, and hands them over in blocks. The last line of the output,
`live records: N`, is read by the monitoring; N other than 0 means a leak and calls somebody.
X
cat > Makefile <<'X'
CXXFLAGS = -std=c++17 -O2 -fno-exceptions -Wall -Wextra

importer: src/main.cpp src/record.hpp src/table.hpp
	g++ $(CXXFLAGS) src/main.cpp -o importer

bench: importer
	@python3 -c "import resource,subprocess,time; t=time.time(); subprocess.run(['./importer','60000'],check=True); print(round(time.time()-t,2),'s,',resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss//1024,'MB')"
X
cat > src/record.hpp <<'X'
#pragma once
#include <string>
#include <vector>

/// One measurement with its samples.
struct Record {
    Record(long number_, std::string station_, std::vector<double> samples_)
        : number(number_), station(std::move(station_)), samples(std::move(samples_)) {}

    long number;
    std::string station;
    std::vector<double> samples;
};
X
cat > src/table.hpp <<'X'
#pragma once
#include <algorithm>
#include <cstddef>
#include <vector>

#include "record.hpp"

class Table {
public:
    void add(Record record) { records_.push_back(std::move(record)); }

    void sort() {
        std::sort(records_.begin(), records_.end(), [](const Record& a, const Record& b) { return a.number < b.number; });
    }

    std::size_t size() const { return records_.size(); }

    /// Removes the last record and returns it.
    Record take() {
        Record last = std::move(records_.back());
        records_.pop_back();
        return last;
    }

private:
    std::vector<Record> records_;
};
X
cat > src/main.cpp <<'X'
#include <cstdio>
#include <cstdlib>

#include "table.hpp"

Record parse(long line) {
    std::vector<double> samples(1000, static_cast<double>(line));
    return Record((line * 7919) % 1000003, "station number " + std::to_string(line % 50), std::move(samples));
}

int main(int argc, char** argv) {
    const long lines = argc > 1 ? std::atol(argv[1]) : 1000;
    double sum = 0;
    {
        Table table;
        for (long line = 0; line < lines; ++line) table.add(parse(line));
        table.sort();
        while (table.size() > 0) sum += table.take().samples[0];
    }
    std::printf("sum: %.0f\n", sum);
}
X
printf 'importer\n' > .gitignore
git add -A; git commit -qm "Importer"
python3 - <<'X'
p='src/record.hpp'; s=open(p).read()
s=s.replace("struct Record {\n","struct Record {\n    inline static long live = 0;\n\n").replace("samples(std::move(samples_)) {}\n","samples(std::move(samples_)) {\n        ++live;\n    }\n    Record(const Record& other) : number(other.number), station(other.station), samples(other.samples) { ++live; }\n    Record& operator=(const Record&) = default;\n    ~Record() { --live; }\n")
open(p,'w').write(s)
p='src/table.hpp'; s=open(p).read()
s=s.replace("    Record take() {\n        Record last = std::move(records_.back());","    Record take() {\n        const Record last = std::move(records_.back());")
open(p,'w').write(s)
p='src/main.cpp'; s=open(p).read()
s=s.replace('    std::printf("sum: %.0f\\n", sum);\n','    std::printf("sum: %.0f\\n", sum);\n    std::printf("live records: %ld\\n", Record::live);\n')
open(p,'w').write(s)
X
git add -A; git commit -qm "Count live records for the monitoring"
