cmake_minimum_required(VERSION 3.8)
project(rviz_embed_cpp)

if(CMAKE_COMPILER_IS_GNUCXX OR CMAKE_CXX_COMPILER_ID MATCHES "Clang")
  add_compile_options(-Wall -Wextra -Wpedantic)
endif()

find_package(ament_cmake REQUIRED)
find_package(rclcpp REQUIRED)
find_package(rviz_common REQUIRED)
find_package(rviz_default_plugins REQUIRED)
find_package(Qt5 REQUIRED COMPONENTS Widgets)

set(CMAKE_AUTOMOC ON)
set(CMAKE_INCLUDE_CURRENT_DIR ON)

add_executable(embedded_rviz_panel src/embedded_rviz_panel.cpp)
target_compile_features(embedded_rviz_panel PUBLIC cxx_std_17)

target_link_libraries(embedded_rviz_panel Qt5::Widgets)
ament_target_dependencies(embedded_rviz_panel rclcpp rviz_common rviz_default_plugins)

install(TARGETS embedded_rviz_panel
  DESTINATION lib/${PROJECT_NAME})

ament_package()
