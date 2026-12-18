/* Archived starter rule: rules/silentnet_starter.yar */
rule SilentNet_JavaLoader
{
    meta:
        description = "Starter rule for SilentNet-style Java loader / Fabric mod masquerade with staged Python payload"
        author = "zerovexz"
        reference = "Original analysis; built from public reporting. Tune against your own samples before production use."
        family = "SilentNet"
    strings:
        $s1 = "silentnet" nocase
        $s2 = "fabric" nocase
        $s3 = "eth_call" nocase
        $s4 = "polygon" nocase
        $s5 = "Library"
        $s6 = "python" nocase
        $s7 = "Run" nocase
    condition:
        $s1 or ($s2 and ($s3 or $s4)) or ($s5 and $s6 and $s7)
}
