from setuptools import find_packages, setup
import os
from glob import glob

package_name = 'gui'

setup(
    name=package_name,
    version='0.0.0',
    packages=find_packages(exclude=['test']),
    data_files=[
        ('share/ament_index/resource_index/packages',
            ['resource/' + package_name]),
        ('share/' + package_name, ['package.xml']),
        # Include UI files in the package
        (os.path.join('lib', 'python3.10', 'site-packages', package_name), 
         glob('gui/gui/*.ui')),
    ],
    install_requires=['setuptools'],
    zip_safe=True,
    maintainer='abdelrhman',
    maintainer_email='abdelrhman@todo.todo',
    description='GUI package for ROV control',
    license='TODO: License declaration',
    extras_require={
        'test': ['pytest'],
    },
    entry_points={
        'console_scripts': [
            'gui = gui.gui:main',
        ],
    },
    include_package_data=True,
    package_data={
        package_name: ['*.ui', '*.py'],
    },
)
