#include <rclcpp/rclcpp.hpp>
#include <std_msgs/msg/string.hpp>
#include <geometry_msgs/msg/twist.hpp>
#include <sstream>
#include <vector>
#include <string>

#define SPIN_DURATION 	1.6		// seconds
#define SPIN_SPEED 		4.3		// rad/s

class InterpretationNode : public rclcpp::Node
{
	public:
		InterpretationNode() : Node("interpretation")
		{
			this->declare_parameter<double>("lin_speed", 0.5);
			this->declare_parameter<double>("ang_speed", 0.5);
			
			_lin_speed = this->get_parameter("lin_speed").as_double();
			_ang_speed = this->get_parameter("ang_speed").as_double();

			_in_animation = false;
			_in_omni_mode = false;

			RCLCPP_INFO(this->get_logger(), "Interperator node started with lin_speed=%f, ang_speed=%f", _lin_speed, _ang_speed);

			_subscriber = this->create_subscription<std_msgs::msg::String>("/gestures", 1, std::bind(&InterpretationNode::gestureCallback, this, std::placeholders::_1));
			_publisher = this->create_publisher<geometry_msgs::msg::Twist>("/cmd_vel", 1);
		}

	private:
		double _lin_speed;
		double _ang_speed;
		bool _in_animation;
		bool _in_omni_mode;
		rclcpp::Subscription<std_msgs::msg::String>::SharedPtr _subscriber;
		rclcpp::Publisher<geometry_msgs::msg::Twist>::SharedPtr _publisher;
		rclcpp::TimerBase::SharedPtr _timer;

		std::vector<std::string> split(const std::string &data, char delimiter)
		{
			std::vector<std::string> result;
			std::stringstream ss(data);
			std::string item;

			while (std::getline(ss, item, delimiter))
			{
				result.push_back(item);
			}

			return result;
		}

		void toggleVerboseMode()
		{
			_in_animation = true;
			_in_omni_mode = !_in_omni_mode;

			auto start_time = this->now();

			_timer = this->create_wall_timer(std::chrono::milliseconds(100), [this, start_time]()
			{
				if ((this->now() - start_time).seconds() < SPIN_DURATION)
				{
					geometry_msgs::msg::Twist spin;
					spin.angular.z = SPIN_SPEED;
					_publisher->publish(spin);
				}
				else
				{
					geometry_msgs::msg::Twist stop;
					_publisher->publish(stop);
					_timer->cancel();
					_in_animation = false;
				}
			});
		}

		void gestureCallback(const std_msgs::msg::String::SharedPtr msg)
		{
			if(_in_animation) return;
						
			auto gestures = split(msg->data, ' ');
			geometry_msgs::msg::Twist cmd;
			
			for (const auto &g : gestures)
			{
				if (g == "palm")
				{
					toggleVerboseMode();
					return;
				}
				if (g == "index")
				{
					cmd.linear.x  =  _lin_speed;
				} 
				else if (g == "victory")
				{
					cmd.linear.x  = -_lin_speed;
				}
				else if (g == "thumb")
				{
					if (_in_omni_mode) cmd.linear.y = _lin_speed;
					else cmd.angular.z = _ang_speed;
				}
				else if (g == "pinky")
				{
					if (_in_omni_mode) cmd.linear.y  = -_lin_speed;
					else cmd.angular.z = -_ang_speed;
				}
			}

			_publisher->publish(cmd);
		}
};

int main(int argc, char * argv[])
{
	rclcpp::init(argc, argv);
	rclcpp::spin(std::make_shared<InterpretationNode>());
	rclcpp::shutdown();
	return 0;
}
