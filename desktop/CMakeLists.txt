cmake_minimum_required(VERSION 3.21)
project(XCoder LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Widgets)
add_executable(XCoder main.cpp)
target_link_libraries(XCoder PRIVATE Qt6::Widgets)

