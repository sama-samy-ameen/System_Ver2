from setuptools import find_packages, setup

package_name = 'joystick'

setup(
    name=package_name,
    version='0.0.0',

    packages=find_packages(exclude=['test']),

    include_package_data=True,
    package_data={
        'joystick': ['ps_keys.json'],
    },

    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
    ],

    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='abdelrhman',
    maintainer_email='abdelrhman@todo.todo',
    description='TODO: Package description',
    license='TODO: License declaration',

    extras_require={
        'test': ['pytest'],
    },

    entry_points={
        'console_scripts': [
            "Joystick_Node = joystick.joystick_node:main"
        ],
    },
)

