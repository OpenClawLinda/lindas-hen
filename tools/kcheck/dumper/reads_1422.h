// 14 kdata entries. 64 CODE/TEXT entries excluded: a negative
// offset is below kdata_base and is not a kdata read.
// Excluded: add_rsp_iret, aslr_fix_end, aslr_fix_start, copyin, copyout, cpu_switch, cr0_clear_store, cr0_load, cr0_write_ret, crypt_message_resolve, decryptMultipleSelfBlocks_epilogue, decryptMultipleSelfBlocks_watchpoint_lr, decryptSelfBlock_epilogue, decryptSelfBlock_watchpoint_lr, doreti_iret, dr2gpr_start, fpkg_pfs_cleanup_keys, fpkg_pfs_clear_key_missing, fpkg_pfs_get_cmac_index, fpkg_pfs_get_cmac_return, fpkg_pfs_get_xts_index, fpkg_pfs_get_xts_return, fpkg_pfs_verify_image_no_key_success, gpr2dr_1_start, gpr2dr_2_start, justreturn, justreturn_pop, loadSelfSegment_epilogue, loadSelfSegment_watchpoint, loadSelfSegment_watchpoint_lr, malloc, mov_cr3_rax_mov_ds, mov_rax_cr0, mov_rax_cr3, mprotect_fix_end, mprotect_fix_start, nop_ret, pop_all_except_rdi_iret, pop_all_iret, push_pop_all_iret, rdmsr_start, rep_movsb_pop_rbp_ret, sceSblAuthMgrSmIsLoadable2, sceSblPfsSetKeys, sceSblServiceCryptAsync, sceSblServiceCryptAsync_deref_singleton, sceSblServiceMailbox, sceSblServiceMailbox_lr_decryptMultipleSelfBlocks, sceSblServiceMailbox_lr_decryptSelfBlock, sceSblServiceMailbox_lr_loadSelfSegment, sceSblServiceMailbox_lr_npdrm_cmd_5, sceSblServiceMailbox_lr_npdrm_cmd_6, sceSblServiceMailbox_lr_sceSblAuthMgrSmFinalize, sceSblServiceMailbox_lr_sceSblPfsClearKey_1, sceSblServiceMailbox_lr_sceSblPfsClearKey_2, sceSblServiceMailbox_lr_verifyHeader, sceSblServiceMailbox_lr_verifyImage, sceSblServiceMailbox_lr_verifySuperBlock, store_rax_rdi, swapgs_add_rsp_iret, syscall_after, syscall_before, syscall_cfi_table_jmp_int3, wrmsr_ret
KDATA_READ(M_something, 0x153db90)
KDATA_READ(allproc, 0x28d9ea0)
KDATA_READ(crypt_singleton_array, 0x2ddde70)
KDATA_READ(gdt_array, 0x2f05600)
KDATA_READ(idt, 0x2f04300)
KDATA_READ(kernel_pmap_store, 0x2e98ff8)
KDATA_READ(mini_syscore_header, 0xf55168)
KDATA_READ(p_sysent, 0xa08)
KDATA_READ(pcpu_array, 0x2f18f80)
KDATA_READ(sysents, 0x1ba950)
KDATA_READ(sysents_ps4, 0x1b20c0)
KDATA_READ(sysentvec, 0xdeddb8)
KDATA_READ(sysentvec_ps4, 0xdedf48)
KDATA_READ(tss_array, 0x2f07000)
