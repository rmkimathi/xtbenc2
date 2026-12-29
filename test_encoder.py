import sys
import time
import unittest

from encoder import Encoder


class EncoderTest(unittest.TestCase):
    def start(self, script, **options):
        encoder = Encoder([sys.executable, '-c', script], **options)
        self.addCleanup(encoder.cancel)
        return encoder

    def collect(self, encoder):
        output = []
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            text, code = encoder.poll()
            output.append(text)
            if code is not None:
                return ''.join(output), code
            time.sleep(0.01)
        self.fail('Encoder did not finish')

    def test_cancel_while_waiting_for_a_line(self):
        encoder = self.start(
            "import sys, time; sys.stderr.write('started\\nframe=1'); "
            "sys.stderr.flush(); time.sleep(5)"
        )
        deadline = time.monotonic() + 10
        while time.monotonic() < deadline:
            text, code = encoder.poll()
            self.assertIsNone(code)
            if text:
                self.assertEqual(text, 'started\n')
                break
            time.sleep(0.01)
        else:
            self.fail('No progress from encoder')
        encoder.cancel()
        _, code = self.collect(encoder)
        self.assertNotEqual(code, 0)

    def test_output_is_drained_before_reporting_exit(self):
        encoder = self.start(
            "import sys; sys.stdout.write('x' * 1000000); "
            "sys.stderr.write('progress\\r' * 600 + 'last line'); sys.exit(7)"
        )
        output, code = self.collect(encoder)
        self.assertEqual(output, 'progress\n' * 600 + 'last line')
        self.assertEqual(code, 7)

    def test_silent_success(self):
        encoder = self.start("pass")
        self.assertEqual(self.collect(encoder), ('', 0))


if __name__ == '__main__':
    unittest.main()
