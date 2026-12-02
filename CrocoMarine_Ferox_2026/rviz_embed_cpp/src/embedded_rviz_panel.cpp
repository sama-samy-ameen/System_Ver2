#include <QApplication>
#include <QTimer>
#include <QVBoxLayout>
#include <QWidget>

#include <cstdio>
#include <memory>

#include <rclcpp/rclcpp.hpp>

#include <rviz_common/config.hpp>
#include <rviz_common/render_panel.hpp>
#include <rviz_common/ros_integration/ros_node_abstraction.hpp>
#include <rviz_common/visualization_manager.hpp>
#include <rviz_common/yaml_config_reader.hpp>

class EmbeddedPanel : public QWidget
{
public:
  EmbeddedPanel(
    const QString & config_path,
    rviz_common::ros_integration::RosNodeAbstractionIface::WeakPtr rviz_ros_node,
    QWidget * parent = nullptr)
  : QWidget(parent), config_path_(config_path)
  {
    auto * layout = new QVBoxLayout(this);
    layout->setContentsMargins(0, 0, 0, 0);

    render_panel_ = new rviz_common::RenderPanel(this);
    layout->addWidget(render_panel_);

    auto clock = std::make_shared<rclcpp::Clock>(RCL_SYSTEM_TIME);
    manager_ = new rviz_common::VisualizationManager(render_panel_, rviz_ros_node, nullptr, clock);
    render_panel_->initialize(manager_);
    manager_->initialize();
    manager_->startUpdate();

    if (!config_path_.isEmpty()) {
      QTimer::singleShot(0, this, [this]() {this->loadConfig();});
    }
  }

private:
  void loadConfig()
  {
    rviz_common::YamlConfigReader reader;
    rviz_common::Config config;
    reader.readFile(config, config_path_);
    manager_->load(config);
  }

  QString config_path_;
  rviz_common::RenderPanel * render_panel_{nullptr};
  rviz_common::VisualizationManager * manager_{nullptr};
};

int main(int argc, char ** argv)
{
  rclcpp::init(argc, argv);
  QApplication app(argc, argv);

  QString config_path;
  if (argc > 1) {
    config_path = QString::fromUtf8(argv[1]);
  }

  auto rviz_ros_node = std::make_shared<rviz_common::ros_integration::RosNodeAbstraction>(
    "embedded_rviz_panel_node");

  EmbeddedPanel panel(config_path, rviz_ros_node);
  panel.setWindowTitle("embedded_rviz_panel_window");
  panel.resize(400, 400);
  panel.show();

  // Print native window id so an external Qt app can embed this window.
  QTimer::singleShot(0, [&panel]() {
    std::printf("WID:%llu\n", static_cast<unsigned long long>(panel.winId()));
    std::fflush(stdout);
  });

  const int rc = app.exec();
  rclcpp::shutdown();
  return rc;
}
