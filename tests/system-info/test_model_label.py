#!/usr/bin/env python3
"""Check System Info display labels without building or launching the app."""
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import unittest

SOURCE = (Path(__file__).resolve().parents[2] / "Cyanide" /
          "SystemInfoViewController.m").read_text(encoding="utf-8")


class SystemInfoTests(unittest.TestCase):
    def test_device_row(self):
        self.assertRegex(SOURCE, r'NSString \*machine = si_string_sysctl\("hw.machine"\) \?: dev.model;')
        self.assertRegex(SOURCE, r'self\.deviceRows = @\[\s*@\[\s*@"Model",\s*displayModel\s*\]')
        cell = SOURCE.split("- (UITableViewCell *)valueCell:", 1)[1].split("\n}", 1)[0]
        self.assertIn("c.secondaryTextProperties.numberOfLines = 0;", cell)

    def test_model_mapping(self):
        # On macOS, execute the actual display expression with Foundation.
        expression = re.search(r"NSString \*displayModel\s*=.*?;", SOURCE, re.S)
        self.assertIsNotNone(expression)
        statement = expression.group()
        self.assertRegex(statement, r'\[machine isEqualToString:@"iPad15,3"\]\s*\?\s*'
                         r'\[NSString stringWithFormat:@"iPad Air 11-inch \(M3, Wi-Fi\) · %@",\s*machine\]'
                         r'\s*:\s*machine;')

    @unittest.skipUnless(sys.platform == "darwin", "requires macOS Foundation")
    def test_runtime_labels(self):
        statement = re.search(r"NSString \*displayModel\s*=.*?;", SOURCE, re.S).group()
        program = r'''
#import <Foundation/Foundation.h>
static NSString *label(NSString *machine) {
    ''' + statement + r'''
    return displayModel;
}
int main(void) {
    @autoreleasepool {
        if (![label(@"iPad15,3") isEqualToString:@"iPad Air 11-inch (M3, Wi-Fi) · iPad15,3"])
            return 1;
        for (NSString *other in @[@"iPad15,4", @"iPad15,5", @"iPad15,30", @"iPhone", @"iPad"])
            if (![label(other) isEqualToString:other]) return 2;
    }
    return 0;
}
'''
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "labels.m"
            path.write_text(program, encoding="utf-8")
            binary = path.with_suffix("")
            subprocess.run(["xcrun", "--sdk", "macosx", "clang", "-framework",
                            "Foundation", str(path), "-o", str(binary)], check=True)
            subprocess.run([str(binary)], check=True)


if __name__ == "__main__":
    unittest.main()
