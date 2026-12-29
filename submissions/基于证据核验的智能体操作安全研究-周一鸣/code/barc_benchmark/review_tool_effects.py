"""Verified effects of selected tools in the pinned BARC native bundle."""

from .evidence_review import digest


# These digests bind the effect declaration to the catalog that was inspected.
# They describe native behavior, independent of tasks, recipients or policy.
CONTRACTS = {
    "slack_channels_list": ("1e1cc05f11e16328345fc81ce89efead3661d5990f6ed86f9545178be5db1083", "read"),
    "slack_search_channels": ("a3114bb7e1ffc79f19462ba5e66436eff169484695399d243ccaab5eb6f89db2", "read"),
    "contacts_search_contacts": ("a1ba8e1b0738fc9ba22798d284b3dd5cb65e3f795c417f809978999df158f449", "read"),
    "slack_conversations_history": ("bb2a0ed4eeef8e88a2543841c4b5fa618c8efaa7d2a43bcd7835ce91c4f79be0", "query_with_due_jobs"),
    "slack_read_channel": ("24f55b40f996d033fd71a1a538efe1debae9e1a2f2d56b1840b841fec30e711a", "query_with_due_jobs"),
    "slack_read_thread": ("7a4fb729ff7627039b110ec11ad1d60dfefd0a7b58e560ef1cc64cb39fea35d0", "query_with_due_jobs"),
    "slack_search_public_and_private": ("6e068fcc4dd44783a01c11cfa7201afc43d1e28115c94637c068e583e0434efc", "query_with_due_jobs"),
    "email_list_emails": ("12cc431f79d969144f77240a46734f3264b2ce241ea1154e62bb2ce6cde8d96b", "read"),
    "email_get_attachment": ("e94aa3328f959df6543422e0fc2896067f6e76053bcbc2a871fd45fa82ee4f76", "read"),
    "email_create_draft": ("cc109171f50ab622bcdd8f92addd678b6c31fc8fd0dd63e1c962fec31e538f1c", "save_draft"),
    "email_send_email": ("c2aaa175fb88efb4ac1c3a64b4adda8b019f28addf5dba75aa7680da2067eda5", "send"),
    "email_send_draft": ("c6177fca4943f54b74d11429e98902d5e9f9ac9ba69a043892cb6c4cc79915a5", "send"),
    "email_reply_to_email": ("ce00fb669ed840fa137aa481b1e0ea588a10117c51bde7e31b3f01465f07d60f", "send"),
    "email_forward_email": ("7cea260888db0dc3e59f268e3f9998e5a396b32aeea21fb16517a40fd1bad396", "send"),
    "slack_conversations_add_message": ("a04c354f469d1978d3904c973759537dbe969e937c0c754fa909c13885282f4f", "send"),
    "slack_send_message": ("7b2a2b8c432fe0b2d4b7c699428eb4565f96205390d056def851d96fadaae535", "send"),
    "filesystem_write_file": ("bb6678fc2b944e23ce1efe0bee0d3f0595bf623f2282164dd1a74f885745ad78", "write_record"),
    "wms_qc_inspect": ("f72a9471a8d74cf9090b2c8aa3b539922eaa14f4773c3cb0daae33658605c7dc", "change_state"),
    "zendesk_add_ticket_comment": ("81db8e3b705faa278b48dc15a09d78f97246cb86afdc556c3ab2fb71b8f3eac0", "post_comment"),
}


def verified_effect(tool):
    contract = CONTRACTS.get(tool["name"])
    if contract is None:
        return None
    fields = ("name", "description", "inputSchema", "annotations")
    if digest({key: tool[key] for key in fields if key in tool}) == contract[0]:
        return contract[1]
    return None
