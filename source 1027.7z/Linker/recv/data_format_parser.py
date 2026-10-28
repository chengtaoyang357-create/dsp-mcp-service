import numpy as np
import numexpr as ne

import os
import re




class Data_format_parser:
    def __init__(self):
        self.repeat_time = 1
        self.pack_byte_num = 1024
        self.pack_cut_bytes = 1008

        self.tags: list[str] = []
        self.str_formats = ''

    def load(self, file_path: str) -> bool:
        if not os.path.exists(file_path):
            return False
        
        with open(file = file_path, mode = 'r', encoding = 'utf-8') as f:
            tmp_pack_formats = f.readlines()
        tmp_repeat_time = -1
        tmp_pack_bytes_num = -1
        tmp_tags: list[str] = []
        tmp_list_formats: list[str] = []
        tmp_time_var_name = ''

        while len(tmp_pack_formats) != 0:
            try:
                # 从而便于在尾端追加信息
                tmp_single_line_format = tmp_pack_formats.pop(0)
            except BaseException:
                break

            single_line_format = tmp_single_line_format.strip(' \n')
            if len(single_line_format) >= 2 and single_line_format[0:2] == '//':
                continue

            tmp_pack_format = [x.strip(' ;') for x in single_line_format.split(' ') if x.strip(' ;') != '']
            len_pack_format = len(tmp_pack_format)
            if len_pack_format >= 2:
                if tmp_pack_format[0] == 'pack_repeat':
                    try:
                        tmp_repeat_time = int(tmp_pack_format[1])
                    except BaseException:
                        tmp_repeat_time = -1
                elif tmp_pack_format[0] == 'pack_byte_num':
                    try:
                        tmp_pack_bytes_num = int(tmp_pack_format[1])
                    except BaseException:
                        tmp_pack_bytes_num = -1
                elif tmp_pack_format[0] == 'pack_bytes_per_sample':
                    try:
                        tmp_pack_bytes_per_sample = int(tmp_pack_format[1])
                    except BaseException:
                        tmp_pack_bytes_per_sample = -1
                elif tmp_pack_format[0] == 'time_var_name':
                    try:
                        # 设置time变量在c文件中的名称
                        tmp_time_var_name = tmp_pack_format[1].strip(' ')
                    except BaseException:
                        pass
                elif tmp_pack_format[0] == 'c_file':
                    try:
                        formats_in_c = self.parse_c_file(tmp_pack_format[1].strip(' \'"'))
                        while len(formats_in_c) != 0:
                            # 将解析的结果原位插入
                            try:
                                format_in_c = formats_in_c.pop()
                                tmp_pack_formats.insert(0, format_in_c)
                            except BaseException:
                                break

                    except BaseException as e:
                        print(e)
                        pass
                else:
                    this_data_class = tmp_pack_format[0].lower()
                    this_tags = ''.join(tmp_pack_format[1:])
                    if ',' in this_tags:
                        this_tags2 = [x.strip(' ') for x in this_tags.split(',') if x != '']
                    else:
                        this_tags2 = [this_tags]

                    if len(this_tags2) > 1:
                        type_len_str = str(len(this_tags2))
                    else:
                        type_len_str = ''
                    is_matched_type = True
                    match this_data_class:
                        case 'uint16' | 'unsigned int':
                            tmp_list_formats.append(f'{type_len_str}H')
                        case 'int16' | 'int':
                            tmp_list_formats.append(f'{type_len_str}h')
                        case 'uint32' | 'unsigned long':
                            tmp_list_formats.append(f'{type_len_str}I')
                        case 'int32' | 'long':
                            tmp_list_formats.append(f'{type_len_str}i')
                        case 'uint64' | 'unsigned long long':
                            tmp_list_formats.append(f'{type_len_str}Q')
                        case 'int64' | 'long long':
                            tmp_list_formats.append(f'{type_len_str}q')
                        case 'float32' | 'float':
                            tmp_list_formats.append(f'{type_len_str}f')
                        case 'float64' | 'double':
                            tmp_list_formats.append(f'{type_len_str}d')
                        case 'skip':
                            tmp_list_formats.append(f'{type_len_str}x')
                            is_matched_type = False
                        case _:
                            is_matched_type = False

                    if is_matched_type:
                        tmp_tags.extend(this_tags2)
            
        if tmp_repeat_time > 0:
            used_size = 0
            real_bytes_size = 0
            for c_type in tmp_list_formats:
                if len(c_type) == 1:
                    this_type = c_type
                    cnt_type = 1
                else:
                    this_type = c_type[-1]
                    cnt_type = int(c_type[0:len(c_type) - 1])
                match this_type:
                    case 'h' | 'H':
                        used_size += 2 * cnt_type
                        real_bytes_size += 2 * cnt_type
                    case 'i' | 'I' | 'f':
                        used_size += 4 * cnt_type
                        real_bytes_size += 4 * cnt_type
                    case 'q' | 'Q' | 'd':
                        used_size += 8 * cnt_type
                        real_bytes_size += 8 * cnt_type
                    case 'x':
                        used_size += 1 * cnt_type
            if used_size <= tmp_pack_bytes_per_sample:
                reset_size = int(tmp_pack_bytes_per_sample - used_size)
                no_data_bytes = int(tmp_pack_bytes_num - tmp_pack_bytes_per_sample * tmp_repeat_time)
                if reset_size != 0:
                    tmp_str_single_formats = f'{"".join(tmp_list_formats)}{reset_size}x'
                else:
                    tmp_str_single_formats = f'{"".join(tmp_list_formats)}'

                self.repeat_time = tmp_repeat_time
                self.pack_byte_num = tmp_pack_bytes_num

                real_tags = []
                if tmp_time_var_name != '':
                    for tag in tmp_tags:
                        if tag == tmp_time_var_name:
                            real_tags.append('time')
                        else:
                            real_tags.append(tag)
                else:
                    real_tags = tmp_tags

                self.tags = real_tags
                self.pack_cut_bytes = self.pack_byte_num - no_data_bytes
                if no_data_bytes == 0:
                    self.str_formats = '<' + tmp_str_single_formats * tmp_repeat_time
                else:
                    self.str_formats = '<' + tmp_str_single_formats * tmp_repeat_time + f'{no_data_bytes}x'
            
            return True
        return False
    
    def parse_c_file(self, file_path: str) -> list[str]:
        format_list = []

        pack_function_list = ['dump_u16_into_buffer', 'dump_i16_into_buffer', 
                              'dump_u32_into_buffer', 'dump_i32_into_buffer',
                              'dump_f32_into_buffer', 'dump_u64_into_buffer',
                              'dump_i64_into_buffer', 'dump_f64_into_buffer',
                              'DUMP_U16_INTO_BUFFER_MACRO', 'DUMP_U32_INTO_BUFFER_MACRO',
                              'DUMP_U64_INTO_BUFFER_MACRO', 'DUMP_I16_INTO_BUFFER_MACRO',
                              'DUMP_I32_INTO_BUFFER_MACRO', 'DUMP_I64_INTO_BUFFER_MACRO',
                              'DUMP_F32_INTO_BUFFER_MACRO', 'DUMP_F64_INTO_BUFFER_MACRO']
        
        pcak_type_dict = {'dump_u16_into_buffer': 'uint16', 'dump_i16_into_buffer': 'int16', 
                              'dump_u32_into_buffer': 'uint32', 'dump_i32_into_buffer': 'int32',
                              'dump_f32_into_buffer': 'float32', 'dump_u64_into_buffer': 'uint64',
                              'dump_i64_into_buffer': 'int64', 'dump_f64_into_buffer': 'float64',
                              'DUMP_U16_INTO_BUFFER_MACRO': 'uint16', 'DUMP_U32_INTO_BUFFER_MACRO': 'uint32',
                              'DUMP_U64_INTO_BUFFER_MACRO': 'uint64', 'DUMP_I16_INTO_BUFFER_MACRO': 'int16',
                              'DUMP_I32_INTO_BUFFER_MACRO': 'int32', 'DUMP_I64_INTO_BUFFER_MACRO': 'int64',
                              'DUMP_F32_INTO_BUFFER_MACRO': 'float32', 'DUMP_F64_INTO_BUFFER_MACRO': 'float64'}

        if os.path.exists(file_path) and os.path.isfile(file_path):
            with open(file_path, 'r', encoding = 'utf-8') as f:
                codes = f.readlines()

            is_dump_start = False
            is_dump_finish = False

            bracket_patten = re.compile('\(+[\S]+\)+')

            for code in codes:
                tmp_code = code.strip(' \n')
                if tmp_code == '':
                    continue

                line_codes = [x for x in tmp_code.split(';') if x]
                for line_code in line_codes:
                    if 'ENET_WRITE_TX_BUFFER_INSIDE_TOP_MACRO' in line_code:
                        is_dump_start = True

                    elif 'ENET_WRITE_TX_BUFFER_INSIDE_BOTTOM_MACRO' in line_code:
                        is_dump_finish = True
                        break

                    elif is_dump_start:
                        t_line_code = line_code.replace(' ', '')
                        if len(t_line_code) >= 2:
                            # 不解析注释的行
                            if t_line_code[0:2] == '//':
                                continue

                            for pack_func in pack_function_list:
                                if pack_func in t_line_code:
                                    break
                            else:
                                # 非pack函数行
                                continue

                            possible_var_names: list[str] = re.findall(bracket_patten, t_line_code)

                            possible_var_name = ''
                            for name in possible_var_names:
                                if pack_func not in name:
                                    possible_var_name = name

                            if possible_var_name != '':
                                possible_var_name = possible_var_name.replace('(', '')
                                possible_var_name = possible_var_name.replace(')', '')
                                format_list.append(f'{pcak_type_dict[pack_func]} {possible_var_name};\n')




                        # for pack_func in pack_function_list:
                        #     if pack_func in line_code:
                        #         break
                        # t_line_code = line_code.replace(' ', '')

                        # possible_var_names: list[str] = re.findall(bracket_patten, t_line_code)

                        # possible_var_name = ''
                        # for name in possible_var_names:
                        #     if pack_func not in name:
                        #         possible_var_name = name

                        # if possible_var_name != '':
                        #     possible_var_name = possible_var_name.replace('(', '')
                        #     possible_var_name = possible_var_name.replace(')', '')
                        #     format_list.append(f'{pcak_type_dict[pack_func]} {possible_var_name};\n')

                if is_dump_finish:
                    break

                


        return format_list











if __name__ == '__main__':
    # a = np.array([4, 9, 2])
    # b = a * 0.0005
    # print(ne.evaluate('sqrt(a)'))
    data_format_parser = Data_format_parser()
    data_format_parser.load('./unpack.formats.c')
    print(data_format_parser.str_formats)
    print(data_format_parser.tags)
    format_in_c = data_format_parser.parse_c_file(
        'F:/Downloads/PID_tuning_28388_grid/grid_tuning_crrc_28388/epwm_ex3_synchronization.c')
    print(format_in_c)


