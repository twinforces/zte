cmake_minimum_required(VERSION 3.16)
project(zte_counter_cpp LANGUAGES CXX)

find_package(ZLIB REQUIRED)

add_executable(zte-counter-cpp png_luma.cpp counter.cpp)
target_compile_features(zte-counter-cpp PRIVATE cxx_std_17)
target_link_libraries(zte-counter-cpp PRIVATE ZLIB::ZLIB)
