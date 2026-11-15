cmake_minimum_required(VERSION 3.21)
project({{ident}} LANGUAGES CXX)
set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_AUTOMOC ON)
find_package(Qt6 REQUIRED COMPONENTS Widgets Test)

add_library({{lower}}_core src/core/title.cpp)          # no Qt: tested on its own
target_include_directories({{lower}}_core PUBLIC src/core)

qt_add_executable({{ident}} src/main.cpp)
target_link_libraries({{ident}} PRIVATE Qt6::Widgets {{lower}}_core)

enable_testing()
qt_add_executable(core_tests tests/core_tests.cpp)
target_link_libraries(core_tests PRIVATE Qt6::Test {{lower}}_core)
add_test(NAME core_tests COMMAND core_tests)
