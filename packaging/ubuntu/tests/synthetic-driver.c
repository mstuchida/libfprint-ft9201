/* SPDX-License-Identifier: LGPL-2.1-or-later
 * Synthetic data only. Include the exact review driver to test its static
 * matcher and template parser without opening a USB device or fprintd.
 */
#include <stdlib.h>
#include "focaltech_ft9201.c"

static void test_flat(void)
{
  guint8 pixels[64 * 80] = {0};
  g_autoptr(Ft9201Features) f = ft9201_features_new(pixels, 64, 80);
  g_assert_cmpuint(f->n, ==, 0);
  g_assert_cmpfloat(ft9201_match_pair(f, f), <, FT9201_MATCH_THRESHOLD);
}

static void test_template(void)
{
  guint8 pixels[64 * 80];
  for (gsize i = 0; i < sizeof pixels; i++) pixels[i] = (guint8)((i * 37 + 19) % 251);
  g_autoptr(GPtrArray) frames = g_ptr_array_new_with_free_func((GDestroyNotify)g_bytes_unref);
  for (guint i = 0; i < FT9201_ENROLL_STAGES; i++)
    g_ptr_array_add(frames, g_bytes_new(pixels, sizeof pixels));
  g_autoptr(FpPrint) print = g_object_new(FP_TYPE_PRINT,
    "driver", "focaltech_ft9201", "device-id", "synthetic-test", NULL);
  g_object_set(print, "fpi-data", ft9201_template_pack(frames, 64, 80), NULL);
  guint8 w = 0, h = 0;
  g_autoptr(GError) error = NULL;
  g_autoptr(GPtrArray) unpacked = ft9201_template_unpack(print, &w, &h, &error);
  g_assert_no_error(error);
  g_assert_cmpuint(w, ==, 64); g_assert_cmpuint(h, ==, 80);
  g_assert_cmpuint(unpacked->len, ==, FT9201_ENROLL_STAGES);
  gsize n = 0;
  const guint8 *data = g_bytes_get_data(g_ptr_array_index(unpacked, 0), &n);
  g_assert_cmpmem(data, n, pixels, sizeof pixels);
}

static void test_malformed(void)
{
  const guint8 blob[3] = {1, 2, 3};
  for (guint mode = 0; mode < 5; mode++) {
    g_autoptr(FpPrint) print = g_object_new(FP_TYPE_PRINT,
      "driver", "focaltech_ft9201", "device-id", "synthetic-test", NULL);
    if (mode == 1) g_object_set(print, "fpi-data", g_variant_new_string("invalid"), NULL);
    if (mode >= 2) g_object_set(print, "fpi-data",
      g_variant_new(FT9201_TEMPLATE_FORMAT, mode == 2 ? 0 : 64, 80,
        g_variant_new_fixed_array(G_VARIANT_TYPE_BYTE, blob, mode == 4 ? 0 : sizeof blob, 1)), NULL);
    guint8 w = 0, h = 0;
    g_autoptr(GError) error = NULL;
    g_autoptr(GPtrArray) frames = ft9201_template_unpack(print, &w, &h, &error);
    g_assert_null(frames); g_assert_nonnull(error);
  }
}

int main(int argc, char **argv)
{
  if (argc == 3 && g_str_equal(argv[1], "threshold")) {
    gdouble expected = g_ascii_strtod(argv[2], NULL);
    g_assert_cmpfloat_with_epsilon(ft9201_match_threshold(), expected, 0.000001);
    return 0;
  }
  g_test_init(&argc, &argv, NULL);
  g_test_add_func("/ft9201/flat-frame-reject", test_flat);
  g_test_add_func("/ft9201/template-roundtrip", test_template);
  g_test_add_func("/ft9201/malformed-template", test_malformed);
  return g_test_run();
}
